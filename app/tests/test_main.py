import pytest
from fastapi.testclient import TestClient

from main import app


@app.get("/boom")
def boom():
    raise RuntimeError("boom")


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_unhandled_error_is_counted_as_500():
    with TestClient(app, raise_server_exceptions=False) as failing_client:
        assert failing_client.get("/boom").status_code == 500
        body = failing_client.get("/metrics").text
    assert 'http_requests_total{method="GET",path="/boom",status="500"}' in body


def test_root_returns_service_name(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["service"] == "k8s-gitops-lab"


def test_healthz_returns_ok(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readyz_returns_200_when_ready(client):
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readyz_returns_503_when_not_ready(client):
    app.state.ready = False
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json() == {"status": "not ready"}


def test_healthz_stays_ok_when_not_ready(client):
    app.state.ready = False
    assert client.get("/healthz").status_code == 200


def test_metrics_counts_requests(client):
    client.get("/")
    body = client.get("/metrics").text
    assert 'http_requests_total{method="GET",path="/",status="200"}' in body
    assert "http_request_duration_seconds_bucket" in body


def test_unknown_path_uses_one_metric_label(client):
    client.get("/no-such-page-123")
    body = client.get("/metrics").text
    assert 'path="unmatched",status="404"' in body
    assert "no-such-page-123" not in body
