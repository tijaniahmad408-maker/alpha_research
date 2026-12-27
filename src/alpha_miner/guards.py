"""Static pre-simulation Fast Expression guardrails based on BRAIN base tier."""

from __future__ import annotations

import re
from dataclasses import dataclass

# All 66 verified base-tier operators unlocked on WorldQuant BRAIN (/learn/operators)
BASE_OPERATORS: frozenset[str] = frozenset(
    {
        # Arithmetic (15)
        "abs",
        "add",
        "densify",
        "divide",
        "inverse",
        "log",
        "max",
        "min",
        "multiply",
        "power",
        "reverse",
        "sign",
        "signed_power",
        "sqrt",
        "subtract",
        # Logical (11 — named ones)
        "and",
        "if_else",
        "is_nan",
        "not",
        "or",
        # Time Series (24)
        "days_from_last_change",
        "hump",
        "kth_element",
        "last_diff_value",
        "ts_arg_max",
        "ts_arg_min",
        "ts_av_diff",
        "ts_backfill",
        "ts_corr",
        "ts_count_nans",
        "ts_covariance",
        "ts_decay_linear",
        "ts_delay",
        "ts_delta",
        "ts_mean",
        "ts_product",
        "ts_quantile",
        "ts_rank",
        "ts_regression",
        "ts_scale",
        "ts_std_dev",
        "ts_step",
        "ts_sum",
        "ts_zscore",
        # Cross Sectional (6)
        "normalize",
        "quantile",
        "rank",
        "scale",
        "winsorize",
        "zscore",
        # Vector (2)
        "vec_avg",
        "vec_sum",
        # Transformational (2)
        "bucket",
        "trade_when",
        # Group (6)
        "group_backfill",
        "group_mean",
        "group_neutralize",
        "group_rank",
        "group_scale",
        "group_zscore",
    }
)

# Commonly hallucinated operators unavailable at base tier
BLOCKED_NON_BASE_OPERATORS: frozenset[str] = frozenset(
    {
        "ts_min",
        "ts_max",
        "ts_ir",
        "ts_skewness",
        "ts_kurtosis",
        "ts_moment",
        "ts_decay_exp_window",
        "decay_linear",
        "decay_exp",
        "stddev",
        "correlation",
        "covariance",
        "delay",
        "delta",
        "indneutralize",
        "group_median",
        "group_sum",
        "group_std_dev",
        "group_count",
        "vector_neut",
        "regression_neut",
        "vec_max",
        "vec_min",
        "vec_count",
        "vec_ir",
        "vec_choose",
        "vec_range",
        "vec_skewness",
        "vec_kurtosis",
        "vec_norm",
        "vec_percentage",
        "vec_powersum",
        "pasteurize",
    }
)

# Saturated patterns already heavily represented in the user's 13 submitted alphas
SATURATED_FIELD_GROUPS: tuple[tuple[str, frozenset[str]], ...] = (
    ("options_pcr_iv", frozenset({"pcr_oi_150", "pcr_oi_120", "pcr_oi_90", "pcr_oi_30", "pcr_oi_20"})),
    ("intraday_horro_anl", frozenset({"anl4_fs_detail_estimates_advanced_af_nd_grossincome_mean"})),
    ("cl1a_submitted_core", frozenset({"anl4_dez1basicafv4_est", "anl4_dez1basicafv4_preest"})),
)

_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_STRING_RE = re.compile(r'"[^"]*"|\'[^\']*\'')
_FUNC_CALL_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(")
_ASSIGN_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)", re.MULTILINE)
_IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
_EPSILON_ADD_RE = re.compile(r"(?:\+|\-)\s*0\.0+1\b|\badd\s*\([^)]*,\s*0\.0+1\s*\)", re.IGNORECASE)
_HUMP_FREEZE_RE = re.compile(r"\bhump\s*=\s*0\.01\b", re.IGNORECASE)
_WS_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class GuardResult:
    valid: bool
    reasons: tuple[str, ...]
    normalized_expression: str


def normalize_expression(expr: str) -> str:
    """Collapse comments and whitespace for duplicate comparison."""
    cleaned = _COMMENT_RE.sub(" ", expr or "")
    cleaned = _WS_RE.sub(" ", cleaned).strip().rstrip(";").strip()
    return cleaned.lower()


def extract_identifiers(expr: str) -> set[str]:
    """Extract likely datafield identifiers (excluding operators, keywords, local vars)."""
    no_comments = _COMMENT_RE.sub(" ", expr or "")
    no_strings = _STRING_RE.sub(" ", no_comments)
    local_vars = set(_ASSIGN_RE.findall(no_strings))
    called_funcs = set(_FUNC_CALL_RE.findall(no_strings))
    reserved = {
        "true",
        "false",
        "filter",
        "std",
        "driver",
        "sigma",
        "rate",
        "range",
        "buckets",
        "skipboth",
        "skipbegin",
        "skipend",
        "nangroup",
        "dense",
        "lookback",
        "lag",
        "rettype",
        "constant",
        "ignore",
        "usestd",
        "limit",
        "longscale",
        "shortscale",
        "hump",
        "gaussian",
        "uniform",
        "cauchy",
        "nan",
    }
    raw_idents = set(_IDENT_RE.findall(no_strings))
    return {
        tok
        for tok in raw_idents
        if tok not in local_vars
        and tok not in called_funcs
        and tok not in BASE_OPERATORS
        and tok.lower() not in reserved
    }


def jaccard_similarity(set_a: set[str], set_b: set[str]) -> float:
    if not set_a or not set_b:
        return 0.0
    union = set_a | set_b
    return len(set_a & set_b) / len(union)


def _has_balanced_parens(text: str) -> bool:
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def validate_expression(
    expr: str,
    *,
    universe: str = "TOP3000",
    existing_expressions: set[str] | None = None,
    submitted_expressions: list[str] | None = None,
    allow_saturated_overlap: bool = False,
    max_field_jaccard_vs_submitted: float = 0.80,
) -> GuardResult:
    """Validate syntax, operator tier, known empirical pitfalls, and uniqueness."""
    reasons: list[str] = []
    if not expr or not expr.strip():
        return GuardResult(False, ("Expression is empty.",), "")

    stripped = _COMMENT_RE.sub(" ", expr).strip()
    no_strings = _STRING_RE.sub('""', stripped)

    if not _has_balanced_parens(no_strings):
        reasons.append("Unbalanced parentheses.")

    if len(stripped) > 2500:
        reasons.append("Expression exceeds 2500 characters.")

    # Check trailing assignment with no final output expression
    statements = [s.strip() for s in stripped.split(";") if s.strip()]
    if not statements:
        reasons.append("Expression has no statements.")
    elif re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*=(?!=)", statements[-1]):
        reasons.append("Final statement is a variable assignment; must evaluate an output expression.")

    # Check function calls against base operator whitelist
    for func in sorted(set(_FUNC_CALL_RE.findall(no_strings))):
        fl = func.lower()
        if fl in BLOCKED_NON_BASE_OPERATORS:
            reasons.append(f"Non-base or legacy operator '{func}' is blocked.")
        elif fl not in BASE_OPERATORS:
            reasons.append(f"Unknown operator '{func}' (not in verified 66 base operators).")

    # Guardrail 1: never add scalar +0.0001 epsilon to typed fields
    if _EPSILON_ADD_RE.search(no_strings):
        reasons.append("Avoid scalar epsilon (+0.0001 / -0.0001); it triggers BRAIN UNITS warnings.")

    # Guardrail 4: hump=0.01 freezes TOP3000 portfolios
    if _HUMP_FREEZE_RE.search(no_strings) and universe.upper() in {"TOP3000", "TOP2000"}:
        reasons.append("hump=0.01 freezes rebalancing on TOP3000/TOP2000; use Decay or ts_decay_linear.")

    # Guardrail 2: naive ts_regression(returns, rel_ret_all, ...) without zscore
    if re.search(r"ts_regression\s*\(\s*returns\s*,\s*rel_ret_all", no_strings):
        reasons.append("Wrap returns and rel_ret_all in zscore() inside ts_regression to prevent UNITS warnings.")

    norm = normalize_expression(expr)

    # Exact duplicate guard against prior simulated/submitted expressions
    if existing_expressions and norm in existing_expressions:
        reasons.append("Exact duplicate of an already-simulated or submitted expression.")

    # Anti-saturation / uniqueness checks against active submitted pool
    if not allow_saturated_overlap:
        lower_no_str = no_strings.lower()
        if "close/open" in lower_no_str.replace(" ", "") or "horro" in lower_no_str:
            reasons.append("Overlaps saturated submitted intraday/horro alpha family.")
        if "pcr_oi_" in lower_no_str and "implied_volatility_call_" in lower_no_str:
            reasons.append("Overlaps saturated submitted options pcr_oi + iv_call alpha family.")

        cand_fields = extract_identifiers(expr)
        for group_name, blocked_fields in SATURATED_FIELD_GROUPS:
            hit = cand_fields & blocked_fields
            if hit:
                reasons.append(
                    f"Uses saturated field(s) {sorted(hit)} from existing submitted family '{group_name}'."
                )

        if submitted_expressions:
            for idx, sub_expr in enumerate(submitted_expressions):
                sub_fields = extract_identifiers(sub_expr)
                sim = jaccard_similarity(cand_fields, sub_fields)
                if sim >= max_field_jaccard_vs_submitted:
                    reasons.append(
                        f"Field overlap too high (Jaccard {sim:.2f} >= {max_field_jaccard_vs_submitted:.2f}) "
                        f"with submitted alpha #{idx + 1}."
                    )
                    break

    return GuardResult(len(reasons) == 0, tuple(reasons), norm)
