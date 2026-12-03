import os
import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def przygotuj_baze():
    # Przed każdym testem tworzymy czystą testową bazę w pliku test.db
    test_engine = create_engine(
        "sqlite:///./test.db", connect_args={"check_same_thread": False}
    )
    main.engine = test_engine
    main.Base.metadata.create_all(bind=test_engine)

    # Dodajemy dwóch użytkowników testowych: admina i zwykłego usera
    with Session(test_engine) as session:
        admin_pw = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode("utf-8")
        user_pw = bcrypt.hashpw(b"user123", bcrypt.gensalt()).decode("utf-8")

        session.add(
            main.User(username="admin", password=admin_pw, roles=["ROLE_ADMIN"])
        )
        session.add(main.User(username="kamil", password=user_pw, roles=["ROLE_USER"]))
        session.commit()

    yield  # Tutaj wykonuje się test

    # Po teście usuwamy plik test.db
    test_engine.dispose()
    if os.path.exists("test.db"):
        os.remove("test.db")


# --- TESTY /login ---
def test_login_poprawny():
    response = client.post("/login", json={"username": "admin", "password": "admin123"})
    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_bledne_haslo():
    response = client.post(
        "/login", json={"username": "admin", "password": "zle_haslo"}
    )
    assert response.status_code == 401


# --- TESTY /users ---
def test_dodanie_usera_jako_admin():
    # 1. Logujemy się jako admin
    login_resp = client.post(
        "/login", json={"username": "admin", "password": "admin123"}
    )
    token = login_resp.json()["access_token"]

    # 2. Wysyłamy zapytanie POST /users z tokenem admina
    headers = {"Authorization": f"Bearer {token}"}
    nowy_user = {"username": "ania", "password": "123", "roles": ["ROLE_USER"]}
    response = client.post("/users", json=nowy_user, headers=headers)

    assert response.status_code == 201
    assert response.json()["username"] == "ania"
    assert response.json()["roles"] == ["ROLE_USER"]


def test_dodanie_usera_bez_uprawnien_admina():
    # 1. Logujemy się jako zwykły user ("kamil")
    login_resp = client.post(
        "/login", json={"username": "kamil", "password": "user123"}
    )
    token = login_resp.json()["access_token"]

    # 2. Próbujemy dodać użytkownika -> powinien być błąd 403
    headers = {"Authorization": f"Bearer {token}"}
    nowy_user = {"username": "ktos", "password": "123", "roles": ["ROLE_USER"]}
    response = client.post("/users", json=nowy_user, headers=headers)

    assert response.status_code == 403


# --- TESTY /user_details ---
def test_user_details_poprawny_token():
    login_resp = client.post(
        "/login", json={"username": "kamil", "password": "user123"}
    )
    token = login_resp.json()["access_token"]

    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/user_details", headers=headers)

    assert response.status_code == 200
    assert response.json()["username"] == "kamil"
    assert response.json()["roles"] == ["ROLE_USER"]


def test_user_details_brak_tokena():
    response = client.get("/user_details")
    assert response.status_code == 401
