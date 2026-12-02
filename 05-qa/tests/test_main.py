import pytest
from fastapi.testclient import TestClient

from src.main import app, items_db

ITEM = {"name": "Laptop", "price": 999.99}


@pytest.fixture
def client():
    items_db.clear()
    with TestClient(app) as test_client:
        yield test_client
    items_db.clear()


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello, QA!"}


@pytest.mark.parametrize("name,price", [("Laptop", 999.99), ("Mouse", 19.5)])
def test_create_item(client, name, price):
    response = client.post("/items/", json={"name": name, "price": price})
    assert response.status_code == 201
    assert response.json() == {"message": f"Item {name} created"}


def test_create_duplicate_item(client):
    assert client.post("/items/", json=ITEM).status_code == 201
    response = client.post("/items/", json=ITEM)
    assert response.status_code == 400
    assert response.json() == {"detail": "Item already exists"}


def test_get_item(client):
    assert client.post("/items/", json=ITEM).status_code == 201
    response = client.get("/items/Laptop")
    assert response.status_code == 200
    assert response.json() == ITEM


def test_get_non_existent_item(client):
    response = client.get("/items/Nonexistent")
    assert response.status_code == 404
    assert response.json() == {"detail": "Item not found"}


def test_get_all_items(client):
    assert client.post("/items/", json=ITEM).status_code == 201
    response = client.get("/items/")
    assert response.status_code == 200
    assert response.json() == [ITEM]


def test_delete_item(client):
    assert client.post("/items/", json=ITEM).status_code == 201
    response = client.delete("/items/Laptop")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/items/Laptop").status_code == 404


def test_delete_non_existent_item(client):
    response = client.delete("/items/Nonexistent")
    assert response.status_code == 404
    assert response.json() == {"detail": "Item not found"}
