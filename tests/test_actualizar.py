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
