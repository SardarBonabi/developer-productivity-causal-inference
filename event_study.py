"""Representative event study. Research under review, full code and data proprietary."""
from dataclasses import replace

import pandas as pd

from access_design import access_design
from causal_design import PoissonDiD
from panel_support import weekly_support


def event_study_design(
    panel: pd.DataFrame, specification: PoissonDiD, *, weight_column: str | None = None
) -> tuple[pd.DataFrame, PoissonDiD]:
    """Replace the two pooled access terms with Italy-by-week indicators.

    Run on the matched rows for a single outcome and segment of interest.
    Week -1 is the reference. The returned contract keeps the original
    controls, fixed effects and clustering for a separate PPML backend.
    Supply weight_column to require positive matching weight in both arms
    every week. Rows and weights are retained. Pass the same weights to the
    estimator separately.
    """
    support = weekly_support(panel, weight_column=weight_column)
    if support.empty or not support["both_arms"].all():
        raise ValueError("Inspect weekly_support for weeks without support in both arms")
    rows = access_design(panel).drop(columns=["italy_x_ban", "italy_x_restoration"])
    italy = rows["country"].eq("Italy")
    terms = {}
    for week in sorted(rows["event_week"].unique()):
        if week == -1:
            continue
        name = f"italy_x_pre_{-week}" if week < 0 else f"italy_x_week_{week}"
        if name in rows:
            raise ValueError(f"Event term already exists: {name}")
        terms[name] = (italy & rows["event_week"].eq(week)).astype("int8")
    return rows.assign(**terms), replace(specification, treatment_terms=tuple(terms))
