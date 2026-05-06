"""
VPDR_BCV mapper — Venezuela Parallel Dollar Rate (BCV component)

Raw source: BCV homepage exchange rate section (www.bcv.org.ve).
Today-only model: each release is a single-row DATA file (no history).

Output format: AfricaAI 2-header-row, single data row.
  Row 0: timeseries CODEs
  Row 1: timeseries descriptions
  Row 2: YYYY-MM-DD | dtr_rate | bcv_rate

Columns:
  [0] date
  [1] VPDR.DTR.B   — Dollartoday Rate (not available from BCV; always None)
  [2] VPDR.BCVR.B  — Central Bank of Venezuela Rate (VEF = VES × 1,000,000)
"""

import sys

import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

COLUMN_HEADERS = {
    "codes": [None, "VPDR.DTR.B", "VPDR.BCVR.B"],
    "descriptions": [None, "Dollartoday Rate", "Central Bank of Venezuela Rate"],
}


def map_to_output(scraped: dict) -> pd.DataFrame:
    """
    Build a single-row AfricaAI DataFrame for today's BCV rate.

    scraped: {"date": "YYYY-MM-DD", "bcv_rate": float}
    """
    if not scraped:
        raise ValueError("No scraped data provided")

    data_row = [
        scraped["date"],
        None,                   # VPDR.DTR.B — not available from BCV source
        scraped["bcv_rate"],    # VPDR.BCVR.B
    ]

    out_rows = [
        COLUMN_HEADERS["codes"],
        COLUMN_HEADERS["descriptions"],
        data_row,
    ]
    return pd.DataFrame(out_rows)


def build_metadata_rows() -> list[dict]:
    meta = []
    for code, desc in zip(COLUMN_HEADERS["codes"][1:], COLUMN_HEADERS["descriptions"][1:]):
        meta.append({
            "CODE": code,
            "DESCRIPTION": desc,
            "FREQUENCY": "D",
            "UNIT": "VEF per USD",
            "SOURCE": "Banco Central de Venezuela (BCV)",
            "SOURCE_URL": "https://www.bcv.org.ve/",
            "NEXT_RELEASE_DATE": "",
        })
    return meta
