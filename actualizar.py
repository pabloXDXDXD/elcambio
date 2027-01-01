"""Fetch the informal USD rate from elTOQUE and write datos.json."""
import json
import os
import sys
import time
from pathlib import Path

import requests

API_URL = "https://tasas.eltoque.com/v2/tasas"
OUTPUT = Path(__file__).resolve().parent / "datos.json"
ATTEMPTS = 4
TIMEOUT = 15


def usd_rate(payload):
    """Extract the USD row from an elTOQUE /v2/tasas payload."""
    for row in payload.get("tasas", []):
        if row.get("moneda") == "USD":
            return {
                "moneda": "USD",
                "valor": row["valor"],
                "calculo": row.get("calculo"),
                "fecha": payload.get("fecha"),
                "hora": payload.get("hora"),
                "zona_horaria": payload.get("zona_horaria"),
                "fuente": "elTOQUE",
            }
    raise ValueError("USD row missing from elTOQUE payload")


def fetch_payload(token):
    """Fetch /v2/tasas, retrying on connection errors and timeouts."""
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    last_error = None
    for attempt in range(ATTEMPTS):
        try:
            response = requests.get(API_URL, headers=headers, timeout=TIMEOUT)
            response.raise_for_status()
            return response.json()
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as error:
            last_error = error
            if attempt + 1 < ATTEMPTS:
                time.sleep(2 * (attempt + 1))
    raise last_error


def write_if_changed(data, path=OUTPUT):
    """Write datos.json only when its content changed. Return True when written."""
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path = Path(path)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8")
    return True


def main():
    token = os.environ.get("ELTOQUE_TOKEN")
    if not token:
        print("ELTOQUE_TOKEN is not set", file=sys.stderr)
        return 1
    data = usd_rate(fetch_payload(token))
    changed = write_if_changed(data)
    print("datos.json " + ("updated" if changed else "unchanged"))
    print(json.dumps(data, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
