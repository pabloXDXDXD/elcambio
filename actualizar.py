"""Fetch the informal USD rate from elTOQUE and write datos.json."""
import json
import os
import sys
import time
from pathlib import Path

import requests

API_URL = "https://tasas.eltoque.com/v2/tasas"
HISTORICO_URL = "https://tasas.eltoque.com/v2/historico"
OUTPUT = Path(__file__).resolve().parent / "datos.json"
HISTORICO_OUTPUT = Path(__file__).resolve().parent / "historico.json"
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


def _get_json(url, token, params=None):
    """GET a JSON endpoint, retrying on connection errors and timeouts."""
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    last_error = None
    for attempt in range(ATTEMPTS):
        try:
            response = requests.get(url, params=params, headers=headers, timeout=TIMEOUT)
            response.raise_for_status()
            return response.json()
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as error:
            last_error = error
            if attempt + 1 < ATTEMPTS:
                time.sleep(2 * (attempt + 1))
    raise last_error


def fetch_payload(token):
    """Return the raw /v2/tasas payload."""
    return _get_json(API_URL, token)


def fetch_historico(token):
    """Return the /v2/historico payload for USD."""
    return _get_json(HISTORICO_URL, token, {"moneda": "USD"})


def previous_day(payload, fecha):
    """Return {fecha, valor} for the latest day before `fecha`, or None."""
    for moneda in payload.get("monedas", []):
        if moneda.get("moneda") != "USD":
            continue
        earlier = [d for d in moneda.get("dias", []) if d.get("fecha", "") < fecha]
        if not earlier:
            return None
        last = max(earlier, key=lambda d: d["fecha"])
        return {"fecha": last["fecha"], "valor": last["valor"]}
    return None


def historico_serie(payload):
    """Return the slim USD daily series {moneda, dias:[{fecha, valor}]}, ascending."""
    for moneda in payload.get("monedas", []):
        if moneda.get("moneda") != "USD":
            continue
        dias = [
            {"fecha": day["fecha"], "valor": day["valor"]}
            for day in moneda.get("dias", [])
            if day.get("fecha") and "valor" in day
        ]
        dias.sort(key=lambda day: day["fecha"])
        return {"moneda": "USD", "dias": dias}
    return None


def write_if_changed(data, path=None):
    """Write datos.json only when its content changed. Return True when written."""
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path = Path(path) if path else OUTPUT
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
    historico = None
    try:
        historico = fetch_historico(token)
    except Exception as error:
        print(f"historico unavailable: {error}", file=sys.stderr)
    if historico is not None:
        anterior = previous_day(historico, data["fecha"])
        if anterior is not None:
            data["anterior"] = anterior
        serie = historico_serie(historico)
        if serie is not None:
            changed_serie = write_if_changed(serie, HISTORICO_OUTPUT)
            print("historico.json " + ("updated" if changed_serie else "unchanged"))
    changed = write_if_changed(data)
    print("datos.json " + ("updated" if changed else "unchanged"))
    print(json.dumps(data, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
