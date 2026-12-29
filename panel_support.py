"""Illustrative support checks. Research under review, full code and data proprietary."""
import pandas as pd
from pandas.api.types import is_bool_dtype

from access_design import matched_weeks, observed_weeks
from feature_validation import validate_feature_input
from study_calendar import study_calendar


def _matching_weights(rows: pd.DataFrame, column: str, segment: str | None) -> pd.Series:
    """Validate the supplied weights independently of the support grid."""
    if not isinstance(column, str) or not column.strip():
        raise ValueError("Supply a matching weight column name")
    identifiers = ["developer", "week", "country"]
    if segment is not None:
        identifiers.append(segment)
    validate_feature_input(rows, identifiers, [column])
    if is_bool_dtype(rows[column]):
        raise ValueError("Supply numeric matching weights instead of flags")
    return rows[column].astype("float64")


def _weighted_arm(arm: pd.DataFrame) -> pd.DataFrame:
    """Count positive weights and compute Kish effective size within each cell."""
    keys = ["segment", "week"]
    weight = arm["weight"]
    # Rescaling cancels in (sum w)^2 / sum(w^2). Each nonzero cell then
    # has a largest weight of one, so squaring cannot overflow or erase the cell.
    peak = arm.groupby(keys, observed=True)["weight"].transform("max")
    scaled = weight.div(peak.where(peak.gt(0), 1.0))
    stats = arm.assign(positive=weight.gt(0), scaled=scaled, squared=scaled.pow(2))
    totals = stats.groupby(keys, observed=True)[["positive", "scaled", "squared"]].sum()
    denominator = totals["squared"].where(totals["positive"].gt(0))
    totals["ess"] = totals["scaled"].pow(2).div(denominator).fillna(0.0)
    return totals[["positive", "ess"]]


def weekly_support(
    panel: pd.DataFrame, segment: str | None = None, *, weight_column: str | None = None
) -> pd.DataFrame:
    """Report observed developer counts by study week and optional baseline segment.

    Supply pre-treatment segment assignments. The italy and comparison columns
    count observed developers, including those with zero weight. With matching
    weights, each arm also reports a positive-weight count and an effective
    sample size (ess), defined here as zero without positive weights. In this
    mode both_arms requires positive weight on each side. This diagnostic
    cannot establish covariate balance or parallel trends.
    """
    return _support_grid(matched_weeks(panel), segment, weight_column)


def supported_outcome_weeks(
    panel: pd.DataFrame, outcome: str, *, weight_column: str | None = None
) -> pd.DataFrame:
    """Require support in both arms before building event-time indicators.

    Keep zero-weight rows in the returned panel. Only positive weights
    contribute to support when a matching weight column is supplied.
    """
    rows = observed_weeks(panel, outcome)
    if rows.empty:
        raise ValueError("No observed outcomes remain. Check coverage before calling weekly_support.")

    support = _support_grid(rows, None, weight_column)
    if not support["both_arms"].all():
        suffix = "_positive" if weight_column is not None else ""
        gaps = []
        for arm in ("italy", "comparison"):
            missing = support.loc[support[arm + suffix].eq(0), "week"]
            if not missing.empty:
                dates = ", ".join(missing.dt.strftime("%Y-%m-%d"))
                gaps.append(f"{arm} ({dates})")
        detail = " and ".join(gaps)
        raise ValueError(f"No support for {detail}. Inspect weekly_support for arm counts.")
    return rows


def _support_grid(
    rows: pd.DataFrame, segment: str | None, weight_column: str | None
) -> pd.DataFrame:
    """Aggregate an already validated panel without re-parsing its weekly keys."""
    if segment is not None:
        if segment not in rows or rows[segment].isna().any():
            raise ValueError("Expected a segment assignment for every row")
        assignments = rows.groupby("developer", observed=True)[segment].nunique()
        if assignments.gt(1).any():
            raise ValueError("Baseline segment must be stable within developer")

    labels = "all" if segment is None else rows[segment]
    cells = rows[["week"]].assign(segment=labels, italy=rows["country"].eq("Italy"))
    cells["comparison"] = ~cells["italy"]
    keys = ["segment", "week"]
    arms = ["italy", "comparison"]
    counts = cells.groupby(keys, observed=True)[arms].sum()
    # Include missing weeks even when neither arm has a row in that week.
    grid = pd.MultiIndex.from_product(
        [cells["segment"].unique(), study_calendar()["week"]], names=keys
    )
    counts = counts.reindex(grid, fill_value=0)
    support_columns = arms
    if weight_column is not None:
        cells["weight"] = _matching_weights(rows, weight_column, segment)
        for arm in arms:
            stats = _weighted_arm(cells.loc[cells[arm]]).reindex(grid, fill_value=0)
            counts[f"{arm}_positive"] = stats["positive"]
            counts[f"{arm}_ess"] = stats["ess"]
        support_columns = ["italy_positive", "comparison_positive"]
    counts["both_arms"] = counts[support_columns].gt(0).all(axis=1)
    return counts.reset_index()
