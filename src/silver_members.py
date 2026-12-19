"""Silver cleaning for members."""
from __future__ import annotations

import pandas as pd

from config.settings import AGE_BAND_MAP, MEMBERSHIP_TYPES
from src.parsing import clean_label, parse_date_series


def normalise_postcode(value):
    """Upper-case, strip, and insert the space in a 6-character no-space postcode."""
    if value is None or str(value).strip() == "" or (isinstance(value, float) and pd.isna(value)):
        return pd.NA
    s = clean_label(value).upper()
    if " " not in s and len(s) == 6:
        s = f"{s[:3]} {s[3:]}"
    return s


def clean_members(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()

    df["join_date"] = parse_date_series(df["join_date"])
    df["age_band"] = df["age_band"].map(
        lambda v: AGE_BAND_MAP.get(clean_label(v).lower(), clean_label(v))
    )
    df["membership_type"] = df["membership_type"].map(clean_label)
    df["postcode"] = df["postcode"].map(normalise_postcode)

    # First remove exact duplicate rows, then keep one row per member_id.
    df = df.drop_duplicates()
    df = df.drop_duplicates(subset="member_id", keep="first").reset_index(drop=True)
    return df
