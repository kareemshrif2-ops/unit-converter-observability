import pytest

from app import app, convert


@pytest.fixture
def client():
    return app.test_client()


def test_convert_function():
    assert convert(5, "km", "m") == 5000


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_convert_endpoint(client):
    response = client.get("/convert?value=1&from=mile&to=km")
    assert response.get_json()["result"] == pytest.approx(1.609344)


@pytest.mark.parametrize("query", [
    "value=1&from=km&to=kg", "value=abc&from=km&to=m",
    "value=1&from=km&to=xyz", "value=nan&from=km&to=m",
])
def test_bad_input_returns_400(client, query):
    assert client.get(f"/convert?{query}").status_code == 400


def test_simulated_error_returns_500(client):
    assert client.get("/simulate-error").status_code == 500


def test_metrics_are_exposed(client):
    client.get("/units")
    assert b"http_requests_total" in client.get("/metrics").data
