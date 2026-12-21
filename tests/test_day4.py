import pytest
from app import create_app
from test_app import VALID_STUDENT


def add(client):
    return client.post("/api/students", json=VALID_STUDENT).get_json()["id"]


def test_get_one(logged_in_client):
    sid = add(logged_in_client)
    assert logged_in_client.get(f"/api/students/{sid}").status_code == 200


def test_get_one_missing(client):
    response = client.get("/api/students/999")
    assert response.status_code == 404
    assert "error" in response.get_json()


def test_update(logged_in_client):
    sid = add(logged_in_client)
    data = dict(VALID_STUDENT, name="Ravi")
    response = logged_in_client.put(f"/api/students/{sid}", json=data)
    assert response.status_code == 200
    assert response.get_json()["name"] == "Ravi"


def test_update_bad_input(logged_in_client):
    sid = add(logged_in_client)
    response = logged_in_client.put(f"/api/students/{sid}", json={})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_update_logged_out(client):
    response = client.put("/api/students/1", json=VALID_STUDENT)
    assert response.status_code == 401


def test_delete(logged_in_client):
    sid = add(logged_in_client)
    assert logged_in_client.delete(f"/api/students/{sid}").status_code == 204
    assert logged_in_client.get(f"/api/students/{sid}").status_code == 404


def test_delete_missing(logged_in_client):
    assert logged_in_client.delete("/api/students/999").status_code == 404


def test_search_and_pages(logged_in_client):
    add(logged_in_client)
    data = logged_in_client.get("/api/students?search=asha&per_page=500").get_json()
    assert data["total"] == 1 and data["pages"] == 1
    assert logged_in_client.get("/api/students?search=%25").get_json()["total"] == 0
    assert logged_in_client.get("/api/students?page=0").status_code == 400


def test_405_is_json(client):
    response = client.patch("/api/students")
    assert response.status_code == 405
    assert "error" in response.get_json()


def test_refuses_to_start_without_secret(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://"})
