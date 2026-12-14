"""Representative access design. Research under review, full code and data proprietary."""
import pandas as pd

from study_calendar import developer_weeks, study_calendar


def matched_weeks(panel: pd.DataFrame) -> pd.DataFrame:
    """Check the geography of an externally matched developer-week panel.

    Pass the eligible rows for one outcome, with any matching weights and
    controls. Each developer carries a single pre-assigned country.
    """
    rows = developer_weeks(panel)
    countries = {"Italy", "France", "Portugal"}
    if "country" not in rows or not rows["country"].isin(countries).all():
        raise ValueError("Expected Italy, France or Portugal for every row")
    country_counts = rows.groupby("developer", observed=True)["country"].nunique()
    if country_counts.gt(1).any():
        raise ValueError("Country assignment must be stable within developer")
    return rows


def access_design(panel: pd.DataFrame) -> pd.DataFrame:
    """Build the two PoissonDiD interactions relative to pre-suspension weeks.

    The inputs describe country-level availability. Individual tool use is
    unobserved. Estimation and inference are outside the sample.
    """
    rows = matched_weeks(panel)
    generated = {"phase", "event_week", "italy_x_ban", "italy_x_restoration"}
    if generated.intersection(rows):
        raise ValueError("Start with the panel before adding access terms")
    rows = rows.merge(study_calendar(), on="week", validate="many_to_one")
    italy = rows["country"].eq("Italy")
    return rows.assign(
        italy_x_ban=(italy & rows["phase"].eq("suspended")).astype("int8"),
        italy_x_restoration=(italy & rows["phase"].eq("restored")).astype("int8"),
    )
