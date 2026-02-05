#!/usr/bin/env python3
"""
Fetch hourly weather from Open-Meteo (no auth), transform, and save to data/output.csv
"""

from __future__ import annotations

import os
import sys
from typing import Any, Dict

import requests
import pandas as pd


API_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_open_meteo(
    latitude: float,
    longitude: float,
    timezone: str = "America/Denver",
) -> Dict[str, Any]:
    params = {
        "latitude": 40.76,
        "longitude": 111.89,
        "hourly": "temperature_2m,precipitation,wind_speed_10m",
        "timezone": "America/Denver",
    }

    # requests.get() with timeout + explicit status code checking
    try:
        resp = requests.get(API_URL, params=params, timeout=10)
    except requests.RequestException as e:
        raise RuntimeError(f"Network error calling Open-Meteo: {e}") from e

    if resp.status_code != 200:
        # Include a small preview of the response to help debugging
        preview = resp.text[:300].replace("\n", " ")
        raise RuntimeError(f"API error {resp.status_code}: {preview}")

    # Parse JSON response
    return resp.json()


def to_dataframe(payload: Dict[str, Any]) -> pd.DataFrame:
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        raise ValueError("Unexpected API response: missing 'hourly' object")

    df = pd.DataFrame(hourly)

    # Transformations (at least two):
    # 1) Column selection
    keep = ["time", "temperature_2m", "precipitation", "wind_speed_10m"]
    missing = [c for c in keep if c not in df.columns]
    if missing:
        raise ValueError(f"Unexpected API response: missing columns {missing}")
    df = df[keep].copy()

    # 2) Renaming columns
    df = df.rename(
        columns={
            "temperature_2m": "temp_c",
            "wind_speed_10m": "wind_kmh",
        }
    )

    # 3) Type coercion
    df["time"] = pd.to_datetime(df["time"], errors="coerce")
    df["temp_c"] = pd.to_numeric(df["temp_c"], errors="coerce")
    df["precipitation"] = pd.to_numeric(df["precipitation"], errors="coerce")
    df["wind_kmh"] = pd.to_numeric(df["wind_kmh"], errors="coerce")

    # 4) Filtering rows (example: drop rows where time failed to parse, keep non-null temps)
    df = df.dropna(subset=["time", "temp_c"]).reset_index(drop=True)

    return df


def main() -> int:
    # Example location: Salt Lake City-ish. Change as you want.
    lat, lon = 40.7608, -111.8910

    payload = fetch_open_meteo(lat, lon)
    df = to_dataframe(payload)

    # Save result to data/output.csv
    out_path = os.path.join("cli_basics\\hw03_venv\\data", "output.csv")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    df.to_csv(out_path, index=False)

    print(f"Wrote {len(df):,} rows to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
