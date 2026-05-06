"""
VPDR_BCV main — Venezuela Parallel Dollar Rate (BCV) pipeline

Fetches today's BCV USD exchange rate and produces a single-row output.
Per runbook: each daily release is a standalone file with no historical data.

Output (relative to VPDR_BCV/):
  output/VPDR_BCV_DATA_YYYYMMDD.xlsx
  output/VPDR_BCV_META_YYYYMMDD.xlsx
  output/VPDR_BCV_YYYYMMDD.ZIP

Usage:
  cd VPDR_BCV
  python main.py
"""

import os
import sys
import zipfile
from datetime import date, timedelta

import openpyxl
import pandas as pd

import mapper
import scraper

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OUTPUT_DIR = "output"
DOWNLOADS_DIR = "downloads"
OUTPUT_PREFIX = "VPDR_BCV"


def _datestamp() -> str:
    return date.today().strftime("%Y%m%d")


def _apply_number_format(filepath: str) -> None:
    wb = openpyxl.load_workbook(filepath)
    ws = wb.active
    for row in ws.iter_rows(min_row=3, min_col=2):
        for cell in row:
            if isinstance(cell.value, (int, float)):
                cell.number_format = "#,##0.##"
    wb.save(filepath)


def _save_data(df: pd.DataFrame, datestamp: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, f"{OUTPUT_PREFIX}_DATA_{datestamp}.xlsx")
    df.to_excel(filepath, index=False, header=False)
    _apply_number_format(filepath)
    print(f"[main] DATA saved: {filepath}")
    return filepath


def _save_metadata(datestamp: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, f"{OUTPUT_PREFIX}_META_{datestamp}.xlsx")

    # Next business day
    next_day = date.today() + timedelta(days=1)
    while next_day.weekday() >= 5:
        next_day += timedelta(days=1)
    next_release = next_day.strftime("%Y-%m-%dT08:20:00")  # 8:20 EST per runbook SLA

    rows = mapper.build_metadata_rows()
    for row in rows:
        row["NEXT_RELEASE_DATE"] = next_release
    pd.DataFrame(rows).to_excel(filepath, index=False)
    print(f"[main] META saved: {filepath}")
    return filepath


def _create_zip(data_path: str, meta_path: str, datestamp: str) -> str:
    zip_path = os.path.join(OUTPUT_DIR, f"{OUTPUT_PREFIX}_{datestamp}.ZIP")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(data_path, arcname=os.path.basename(data_path))
        zf.write(meta_path, arcname=os.path.basename(meta_path))
    print(f"[main] ZIP created: {zip_path}")
    return zip_path


def run() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)

    print("[main] Step 1: Fetching BCV USD rate...")
    scraped = scraper.fetch_rate(downloads_dir=DOWNLOADS_DIR)

    if not scraped:
        print("[main] ERROR: Scrape failed — aborting")
        return

    print(f"[main] Scraped: date={scraped['date']}  bcv_rate={scraped['bcv_rate']:,.2f} VEF")

    print("[main] Step 2: Building output DataFrame...")
    out_df = mapper.map_to_output(scraped)
    print(f"[main] Data row: {out_df.iloc[2, 0]}  BCV={out_df.iloc[2, 2]}")

    print("[main] Step 3: Saving files...")
    datestamp = _datestamp()
    data_path = _save_data(out_df, datestamp)
    meta_path = _save_metadata(datestamp)
    _create_zip(data_path, meta_path, datestamp)

    print("[main] Done.")


if __name__ == "__main__":
    run()
