import json

import pytest
import requests

import actualizar


SAMPLE = {
    "fecha": "2027-01-01",
    "hora": "10:00:10",
    "tasas": [
        {"calculo": "mediana", "moneda": "USD", "nombre": "Dólar estadounidense", "tipo": "divisa", "valor": 970.0},
        {"calculo": "mediana", "moneda": "EUR", "nombre": "Euro", "tipo": "divisa", "valor": 1005.0},
    ],
    "zona_horaria": "America/Havana",
}

HISTORICO = {
    "desde": "2026-10-04",
    "hasta": "2027-01-01",
    "monedas": [
        {
            "moneda": "USD",
            "dias": [
                {"fecha": "2026-12-30", "valor": 975.0, "calculo": "mediana", "mediana": 975.0},
                {"fecha": "2026-12-31", "valor": 970.0, "calculo": "mediana", "mediana": 970.0},
                {"fecha": "2027-01-01", "valor": 970.0, "calculo": "mediana", "mediana": 970.0},
            ],
        }
    ],
}


class FakeResponse:
    def __init__(self, payload=None, status=200):
        self.payload = payload
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"{self.status_code}")

    def json(self):
        return self.payload


def test_usd_rate_extracts_usd_row():
    data = actualizar.usd_rate(SAMPLE)

    assert data["moneda"] == "USD"
    assert data["valor"] == 970.0
    assert data["calculo"] == "mediana"
    assert data["fecha"] == "2027-01-01"
    assert data["hora"] == "10:00:10"
    assert data["zona_horaria"] == "America/Havana"
    assert data["fuente"] == "elTOQUE"


def test_usd_rate_raises_when_usd_row_missing():
    payload = {"fecha": "2027-01-01", "hora": "10:00:10", "tasas": []}

    with pytest.raises(ValueError):
        actualizar.usd_rate(payload)


def test_fetch_payload_retries_connection_errors_until_success(monkeypatch):
    state = {"attempts": 0}

    def flaky_get(*args, **kwargs):
        state["attempts"] += 1
        if state["attempts"] < 3:
            raise requests.exceptions.ConnectionError("connection reset")
        return FakeResponse(SAMPLE)

    monkeypatch.setattr(actualizar.requests, "get", flaky_get)
    monkeypatch.setattr(actualizar.time, "sleep", lambda seconds: None)

    assert actualizar.fetch_payload("dummy") == SAMPLE
    assert state["attempts"] == 3


def test_fetch_payload_does_not_retry_http_errors(monkeypatch):
    state = {"attempts": 0}

    def unauthorized_get(*args, **kwargs):
        state["attempts"] += 1
        return FakeResponse({}, status=401)

    monkeypatch.setattr(actualizar.requests, "get", unauthorized_get)
    monkeypatch.setattr(actualizar.time, "sleep", lambda seconds: None)

    with pytest.raises(requests.exceptions.HTTPError):
        actualizar.fetch_payload("dummy")
    assert state["attempts"] == 1


def test_write_if_changed_writes_once(tmp_path):
    path = tmp_path / "datos.json"
    data = actualizar.usd_rate(SAMPLE)

    assert actualizar.write_if_changed(data, path) is True
    assert actualizar.write_if_changed(data, path) is False

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved == data


def test_main_requires_token(monkeypatch, tmp_path):
    monkeypatch.delenv("ELTOQUE_TOKEN", raising=False)
    monkeypatch.setattr(actualizar, "OUTPUT", tmp_path / "datos.json")

    assert actualizar.main() == 1
    assert not (tmp_path / "datos.json").exists()


def test_previous_day_returns_latest_day_before_fecha():
    assert actualizar.previous_day(HISTORICO, "2027-01-01") == {"fecha": "2026-12-31", "valor": 970.0}


def test_previous_day_returns_none_when_no_earlier_day():
    payload = {"monedas": [{"moneda": "USD", "dias": [{"fecha": "2027-01-01", "valor": 970.0}]}]}

    assert actualizar.previous_day(payload, "2027-01-01") is None


def test_previous_day_skips_missing_days():
    payload = {"monedas": [{"moneda": "USD", "dias": [
        {"fecha": "2026-12-29", "valor": 975.0},
        {"fecha": "2027-01-01", "valor": 970.0},
    ]}]}

    assert actualizar.previous_day(payload, "2027-01-01") == {"fecha": "2026-12-29", "valor": 975.0}


def test_historico_serie_slims_and_sorts_days():
    payload = {"monedas": [
        {"moneda": "EUR", "dias": [{"fecha": "2027-01-01", "valor": 1005.0}]},
        {"moneda": "USD", "dias": [
            {"fecha": "2027-01-01", "valor": 970.0, "calculo": "mediana", "mediana": 970.0},
            {"fecha": "2026-12-30", "valor": 975.0, "calculo": "mediana", "mediana": 975.0},
        ]},
    ]}

    assert actualizar.historico_serie(payload) == {
        "moneda": "USD",
        "dias": [
            {"fecha": "2026-12-30", "valor": 975.0},
            {"fecha": "2027-01-01", "valor": 970.0},
        ],
    }


def test_main_adds_previous_day(monkeypatch, tmp_path):
    monkeypatch.setenv("ELTOQUE_TOKEN", "dummy")
    monkeypatch.setattr(actualizar, "OUTPUT", tmp_path / "datos.json")
    monkeypatch.setattr(actualizar, "HISTORICO_OUTPUT", tmp_path / "historico.json")
    monkeypatch.setattr(actualizar, "fetch_payload", lambda token: SAMPLE)
    monkeypatch.setattr(actualizar, "fetch_historico", lambda token: HISTORICO)

    assert actualizar.main() == 0
    saved = json.loads((tmp_path / "datos.json").read_text(encoding="utf-8"))
    assert saved["anterior"] == {"fecha": "2026-12-31", "valor": 970.0}


def test_main_writes_historico_serie(monkeypatch, tmp_path):
    monkeypatch.setenv("ELTOQUE_TOKEN", "dummy")
    monkeypatch.setattr(actualizar, "OUTPUT", tmp_path / "datos.json")
    monkeypatch.setattr(actualizar, "HISTORICO_OUTPUT", tmp_path / "historico.json")
    monkeypatch.setattr(actualizar, "fetch_payload", lambda token: SAMPLE)
    monkeypatch.setattr(actualizar, "fetch_historico", lambda token: HISTORICO)

    assert actualizar.main() == 0
    saved = json.loads((tmp_path / "historico.json").read_text(encoding="utf-8"))
    assert saved == {
        "moneda": "USD",
        "dias": [
            {"fecha": "2026-12-30", "valor": 975.0},
            {"fecha": "2026-12-31", "valor": 970.0},
            {"fecha": "2027-01-01", "valor": 970.0},
        ],
    }


def test_main_writes_without_previous_day_when_historico_fails(monkeypatch, tmp_path):
    monkeypatch.setenv("ELTOQUE_TOKEN", "dummy")
    monkeypatch.setattr(actualizar, "OUTPUT", tmp_path / "datos.json")
    monkeypatch.setattr(actualizar, "HISTORICO_OUTPUT", tmp_path / "historico.json")
    monkeypatch.setattr(actualizar, "fetch_payload", lambda token: SAMPLE)

    def boom(token):
        raise RuntimeError("historico down")

    monkeypatch.setattr(actualizar, "fetch_historico", boom)

    assert actualizar.main() == 0
    saved = json.loads((tmp_path / "datos.json").read_text(encoding="utf-8"))
    assert saved["valor"] == 970.0
    assert "anterior" not in saved
    assert not (tmp_path / "historico.json").exists()
