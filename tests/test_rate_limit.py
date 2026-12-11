
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.services import rate_limit


def create_test_client():
    app = FastAPI()

    @app.post(
        "/submit",
        dependencies=[Depends(rate_limit.enforce_public_rate_limit)],
    )
    def submit():
        return {"message": "accepted"}

    return TestClient(app)


def setup_function():
    rate_limit._requests.clear()


def test_first_five_submissions_are_accepted():
    client = create_test_client()

    for _ in range(5):
        response = client.post("/submit")
        assert response.status_code == 200


def test_sixth_submission_is_rejected():
    client = create_test_client()

    for _ in range(5):
        client.post("/submit")

    response = client.post("/submit")

    assert response.status_code == 429
    assert response.json()["detail"] == (
        "Too many submissions. Please try again later."
    )


def test_rate_limit_returns_retry_after_header():
    client = create_test_client()

    for _ in range(5):
        client.post("/submit")

    response = client.post("/submit")

    assert response.status_code == 429
    assert "Retry-After" in response.headers
    assert int(response.headers["Retry-After"]) > 0


def test_rate_limit_resets_after_window(monkeypatch):
    current_time = [1000.0]
    monkeypatch.setattr(
        rate_limit,
        "monotonic",
        lambda: current_time[0],
    )

    client = create_test_client()

    for _ in range(5):
        assert client.post("/submit").status_code == 200

    assert client.post("/submit").status_code == 429

    current_time[0] += rate_limit.WINDOW_SECONDS + 1

    response = client.post("/submit")

    assert response.status_code == 200
