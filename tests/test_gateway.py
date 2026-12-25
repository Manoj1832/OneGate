from fastapi.testclient import TestClient
from app.main import app
def test_rejects_bad_key():
    r = TestClient(app).post("/chat", json={"message": "hi"},
    headers={"x-api-key": "wrong"})
    assert r.status_code == 401