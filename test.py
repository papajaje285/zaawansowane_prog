from datetime import datetime, timedelta, timezone
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import ALGORITHM, SECRET_KEY, Base, User, app, get_db, hash_password

TEST_DATABASE_URL = "sqlite://"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(name="db_session")
def db_session_fixture():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(name="client")
def client_fixture(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(name="seed_users")
def seed_users_fixture(db_session):
    admin = User(
        username="admin",
        hashed_password=hash_password("admin123"),
        roles=["ROLE_ADMIN"],
    )
    regular_user = User(
        username="janek",
        hashed_password=hash_password("user123"),
        roles=["ROLE_USER"],
    )
    db_session.add_all([admin, regular_user])
    db_session.commit()


# ==========================================
# 1. TESTY /login
# ==========================================
def test_login_success(client, seed_users):
    response = client.post(
        "/login", json={"username": "admin", "password": "admin123"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert "access_token" in body

    # Sprawdzenie zawartości wygenerowanego tokena
    decoded = jwt.decode(body["access_token"], SECRET_KEY, algorithms=[ALGORITHM])
    assert decoded["sub"] == "admin"
    assert "ROLE_ADMIN" in decoded["roles"]


def test_login_invalid_credentials(client, seed_users):
    # Złe hasło
    res_wrong_pw = client.post(
        "/login", json={"username": "admin", "password": "wrong_password"}
    )
    assert res_wrong_pw.status_code == 401
    assert res_wrong_pw.json()["detail"] == "Invalid credentials"

    # Nieistniejący użytkownik
    res_no_user = client.post(
        "/login", json={"username": "nieistnieje", "password": "admin123"}
    )
    assert res_no_user.status_code == 401


# ==========================================
# 2. TESTY /users (autoryzacja i uprawnienia ROLE_ADMIN)
# ==========================================
def test_create_user_as_admin(client, seed_users):
    # Logowanie jako admin
    login_res = client.post(
        "/login", json={"username": "admin", "password": "admin123"}
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Dodanie nowego użytkownika
    create_res = client.post(
        "/users",
        json={"username": "nowy_user", "password": "secret_password", "roles": ["ROLE_USER"]},
        headers=headers,
    )
    assert create_res.status_code == 201
    data = create_res.json()
    assert data["username"] == "nowy_user"
    assert data["roles"] == ["ROLE_USER"]
    assert "hashed_password" not in data

    # Weryfikacja, że nowo utworzony użytkownik może się zalogować
    new_login = client.post(
        "/login", json={"username": "nowy_user", "password": "secret_password"}
    )
    assert new_login.status_code == 200


def test_create_user_without_admin_role_forbidden(client, seed_users):
    # Logowanie jako zwykły użytkownik (bez ROLE_ADMIN)
    login_res = client.post(
        "/login", json={"username": "janek", "password": "user123"}
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        "/users",
        json={"username": "haker", "password": "123", "roles": ["ROLE_ADMIN"]},
        headers=headers,
    )
    assert response.status_code == 403
    assert "ROLE_ADMIN" in response.json()["detail"]


def test_create_user_without_token(client, seed_users):
    response = client.post(
        "/users",
        json={"username": "anonim", "password": "123", "roles": ["ROLE_USER"]},
    )
    # HTTPBearer zwraca 401/403 przy braku nagłówka Authorization
    assert response.status_code in (401, 403)


# ==========================================
# 3. TESTY /user_details
# ==========================================
def test_user_details_valid_token(client, seed_users):
    login_res = client.post(
        "/login", json={"username": "janek", "password": "user123"}
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/user_details", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "janek"
    assert data["roles"] == ["ROLE_USER"]
    assert "user_id" in data


def test_user_details_no_token_or_invalid_token(client, seed_users):
    # Brak nagłówka Authorization
    res_no_token = client.get("/user_details")
    assert res_no_token.status_code in (401, 403)

    # Niepoprawny podpis tokena
    res_bad_token = client.get(
        "/user_details", headers={"Authorization": "Bearer niepoprawny.token.jwt"}
    )
    assert res_bad_token.status_code == 401

    # Wygasły token
    expired_payload = {
        "sub": "janek",
        "roles": ["ROLE_USER"],
        "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
    }
    expired_token = jwt.encode(expired_payload, SECRET_KEY, algorithm=ALGORITHM)
    res_expired = client.get(
        "/user_details", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert res_expired.status_code == 401
    assert res_expired.json()["detail"] == "Token has expired"