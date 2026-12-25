"""Representative weekly activity pipeline for research under review.

The full research code and data are proprietary. This sample connects
validated collection records to the public developer-week measures.
"""
from collections.abc import Iterable

import pandas as pd

from collection_contracts import Record
from collection_transforms import ACTIVITIES, normalize_page
from panel_features import weekly_activity
from study_calendar import developer_weeks
from weekly_adoption import weekly_adoption


def weekly_activity_from_records(records: Iterable[Record]) -> pd.DataFrame:
    """Build activity outcomes from one snapshot of complete study weeks.

    Each record represents a full developer-week. Reject repeated keys and
    duplicate weeks before aggregation. A covered week can have zero counts.
    Weeks absent from the snapshot stay absent.
    """
    rows = ({**record.values, "record_key": record.key} for record in records)
    validated = normalize_page("weekly_activity", rows)
    panel = pd.DataFrame.from_records(
        (record.values for record in validated),
        columns=["developer_key", "week", *ACTIVITIES],
    ).rename(columns={"developer_key": "developer"})
    panel = developer_weeks(panel)

    # Use the same numeric scale as weekly_activity before adding counts.
    # This also gives an empty snapshot a numeric activity schema.
    panel = panel.astype({name: "float64" for name in ACTIVITIES})
    started = panel.pop("discussions_started")
    answered = panel.pop("discussions_answered")
    panel["discussions"] = started + answered
    return weekly_activity(panel)


def weekly_outcomes(
    records: Iterable[Record], repositories: pd.DataFrame,
    language_columns: list[str], coverage: pd.DataFrame,
) -> pd.DataFrame:
    """Combine the two observation histories without imputing missing weeks.

    Activity records and verified language histories can cover different
    developer-weeks. Retain both sets of keys and mark each source explicitly.
    Select the relevant observed rows before fitting an outcome-specific model.
    """
    activity = weekly_activity_from_records(records)
    adoption = weekly_adoption(repositories, language_columns, coverage)
    panel = activity.merge(
        adoption, on=["developer", "week"], how="outer",
        validate="one_to_one", indicator=True,
    )
    source = panel.pop("_merge")
    panel["activity_observed"] = source.ne("right_only")
    panel["history_complete"] = source.ne("left_only")
    panel["new_languages"] = panel["new_languages"].astype("Int64")
    return panel
