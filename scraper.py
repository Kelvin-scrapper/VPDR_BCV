"""
VPDR_BCV scraper — Venezuela Parallel Dollar Rate (BCV component)
Source: https://www.bcv.org.ve/

Navigation:
  1. Load BCV homepage
  2. Find the "Tipo de Cambio de Referencia" section (div.view-tipo-de-cambio)
  3. Extract USD rate from div.field-content containing "USD"
  4. Parse "Fecha Valor" date from the section text (Spanish format)
  5. Multiply rate by 1,000,000 to convert VES → VEF

Note: VPDR.DTR.B (Dollartoday Rate) is not available from this source and is left as None.
Note: Values on the BCV site are in VES. Multiply by 1,000,000 to get VEF.

Returns:
  {"date": "YYYY-MM-DD", "bcv_rate": float}
  or {} on failure.

Usage:
  from scraper import fetch_rate
  data = fetch_rate()
"""

import os
import re
import sys
import warnings
from datetime import date

import requests
from bs4 import BeautifulSoup

warnings.filterwarnings("ignore", message="Unverified HTTPS request")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BCV_URL = "https://www.bcv.org.ve/"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}
_VES_TO_VEF = 1_000_000

_ES_MONTHS = {
    "enero": "01", "febrero": "02", "marzo": "03", "abril": "04",
    "mayo": "05", "junio": "06", "julio": "07", "agosto": "08",
    "septiembre": "09", "octubre": "10", "noviembre": "11", "diciembre": "12",
}


def _parse_spanish_date(text: str) -> str | None:
    """
    Parse a Spanish-format date string like 'Miércoles, 06 Mayo 2026'
    into 'YYYY-MM-DD'. Returns None if parsing fails.
    """
    m = re.search(r"(\d{1,2})\s+(\w+)\s+(\d{4})", text, re.IGNORECASE)
    if not m:
        return None
    day, month_es, year = m.group(1), m.group(2).lower(), m.group(3)
    month_num = _ES_MONTHS.get(month_es)
    if not month_num:
        return None
    return f"{year}-{month_num}-{day.zfill(2)}"


def fetch_rate(downloads_dir: str = "downloads") -> dict:
    """
    Fetch today's BCV USD exchange rate from www.bcv.org.ve.
    Returns {"date": "YYYY-MM-DD", "bcv_rate": float} or {} on failure.
    """
    os.makedirs(downloads_dir, exist_ok=True)

    print(f"[scraper] Fetching {BCV_URL}...")
    try:
        r = requests.get(BCV_URL, headers=_HEADERS, verify=False, timeout=30)
        r.raise_for_status()
    except Exception as e:
        print(f"[scraper] ERROR: {e}")
        return {}

    # Save debug page
    with open(os.path.join(downloads_dir, "debug_bcv.html"), "w", encoding="utf-8") as f:
        f.write(r.text)

    soup = BeautifulSoup(r.text, "html.parser")

    # ── Find exchange rate section ────────────────────────────────────────────
    rate_view = soup.find("div", class_=re.compile(r"view-tipo-de-cambio"))
    if not rate_view:
        print("[scraper] ERROR: Exchange rate section not found")
        return {}

    # ── Extract USD rate ──────────────────────────────────────────────────────
    usd_rate_ves = None
    for fc in rate_view.find_all("div", class_="field-content"):
        txt = fc.get_text(strip=True)
        if "USD" in txt:
            # Format: "USD493,37650000" or "USD 493,37650000"
            m = re.search(r"USD\s*([\d,]+)", txt)
            if m:
                raw = m.group(1).replace(",", ".")
                try:
                    usd_rate_ves = float(raw)
                except ValueError:
                    pass
            break

    if usd_rate_ves is None:
        print("[scraper] ERROR: USD rate not found in page")
        return {}

    # ── Extract value date ────────────────────────────────────────────────────
    full_text = rate_view.get_text(" ", strip=True)
    # Look for "Fecha Valor: DayName, DD Month YYYY"
    fecha_match = re.search(r"Fecha Valor[:\s]+(.+)", full_text)
    rate_date = None
    if fecha_match:
        rate_date = _parse_spanish_date(fecha_match.group(1))

    if rate_date is None:
        # Fallback: look in any date-display-single within the section
        ds = rate_view.find("div", class_="date-display-single")
        if ds:
            rate_date = _parse_spanish_date(ds.get_text())

    if rate_date is None:
        # Last resort: use today
        rate_date = date.today().strftime("%Y-%m-%d")
        print(f"[scraper] WARNING: Could not parse date — using today ({rate_date})")

    # ── Convert VES → VEF ─────────────────────────────────────────────────────
    bcv_rate_vef = usd_rate_ves * _VES_TO_VEF
    print(f"[scraper] BCV USD rate: {usd_rate_ves} VES  →  {bcv_rate_vef:,.2f} VEF")
    print(f"[scraper] Value date: {rate_date}")

    return {"date": rate_date, "bcv_rate": bcv_rate_vef}


if __name__ == "__main__":
    result = fetch_rate()
    print("Result:", result)
