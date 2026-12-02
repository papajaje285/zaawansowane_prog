import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import Base, Links, Movies, Ratings, Tags, app, get_db

# Baza SQLite w pamięci na potrzeby testów integracyjnych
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


@pytest.fixture(name="seed_data")
def seed_data_fixture(db_session):
    # Po 2 rekordy dla każdego zasobu
    movies = [
        Movies(
            movieId=1, title="Toy Story (1995)", genres="Adventure|Animation|Children"
        ),
        Movies(movieId=2, title="Jumanji (1995)", genres="Adventure|Children|Fantasy"),
    ]
    links = [
        Links(movieId=1, imdbId="0114709", tmdbId="862"),
        Links(movieId=2, imdbId="0113497", tmdbId="8844"),
    ]
    ratings = [
        Ratings(userId=1, movieId=1, rating=4.0, timestamp=964982703),
        Ratings(userId=1, movieId=2, rating=3.5, timestamp=964981247),
    ]
    tags = [
        Tags(userId=2, movieId=1, tag="pixar", timestamp=1445714994),
        Tags(userId=2, movieId=2, tag="board game", timestamp=1445715051),
    ]
    db_session.add_all(movies + links + ratings + tags)
    db_session.commit()


# ==========================================
# TESTY: MOVIES
# ==========================================
def test_get_movies_list(client, seed_data):
    response = client.get("/movies")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["title"] == "Toy Story (1995)"


def test_get_movie_item_and_not_found(client, seed_data):
    # Istniejący element
    res_ok = client.get("/movies/1")
    assert res_ok.status_code == 200
    assert res_ok.json()["movieId"] == 1
    assert res_ok.json()["title"] == "Toy Story (1995)"

    # Nieistniejący element -> 404
    res_404 = client.get("/movies/999")
    assert res_404.status_code == 404


def test_create_movie(client, seed_data):
    payload = {"title": "Grumpier Old Men (1995)", "genres": "Comedy|Romance"}
    response = client.post("/movies", json=payload)
    assert response.status_code == 201

    created_data = response.json()
    created_id = created_data["movieId"]
    assert created_id == 3
    assert created_data["title"] == "Grumpier Old Men (1995)"

    # Weryfikacja w bazie przez GET po wygenerowanym ID
    get_res = client.get(f"/movies/{created_id}")
    assert get_res.status_code == 200
    assert get_res.json()["genres"] == "Comedy|Romance"


def test_update_movie(client, seed_data):
    payload = {"title": "Toy Story UPDATED", "genres": "Animation"}
    response = client.put("/movies/1", json=payload)
    assert response.status_code == 200
    assert response.json()["title"] == "Toy Story UPDATED"

    # Weryfikacja czy zmiana zapisała się w bazie
    check = client.get("/movies/1").json()
    assert check["title"] == "Toy Story UPDATED"
    assert check["genres"] == "Animation"

    # Aktualizacja nieistniejącego -> 404
    assert client.put("/movies/999", json=payload).status_code == 404


def test_delete_movie(client, seed_data):
    response = client.delete("/movies/1")
    assert response.status_code == 200

    # Weryfikacja usunięcia
    assert client.get("/movies/1").status_code == 404
    assert len(client.get("/movies").json()) == 1
    assert client.delete("/movies/1").status_code == 404


# ==========================================
# TESTY: LINKS
# ==========================================
def test_get_links_list(client, seed_data):
    response = client.get("/links")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_link_item_and_not_found(client, seed_data):
    res_ok = client.get("/links/1")
    assert res_ok.status_code == 200
    assert res_ok.json()["imdbId"] == "0114709"

    assert client.get("/links/999").status_code == 404


def test_create_link(client, seed_data):
    payload = {"movieId": 3, "imdbId": "0113228", "tmdbId": "15602"}
    response = client.post("/links", json=payload)
    assert response.status_code == 201
    assert response.json()["tmdbId"] == "15602"

    assert client.get("/links/3").status_code == 200


def test_update_link(client, seed_data):
    payload = {"imdbId": "9999999", "tmdbId": "11111"}
    response = client.put("/links/1", json=payload)
    assert response.status_code == 200

    check = client.get("/links/1").json()
    assert check["imdbId"] == "9999999"
    assert check["tmdbId"] == "11111"
    assert client.put("/links/999", json=payload).status_code == 404


def test_delete_link(client, seed_data):
    response = client.delete("/links/2")
    assert response.status_code == 200
    assert client.get("/links/2").status_code == 404
    assert len(client.get("/links").json()) == 1


# ==========================================
# TESTY: RATINGS
# ==========================================
def test_get_ratings_list(client, seed_data):
    response = client.get("/ratings")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_rating_item_and_not_found(client, seed_data):
    res_ok = client.get("/ratings/1")
    assert res_ok.status_code == 200
    assert res_ok.json()["rating"] == 4.0

    assert client.get("/ratings/999").status_code == 404


def test_create_rating(client, seed_data):
    payload = {"userId": 2, "movieId": 1, "rating": 5.0, "timestamp": 1700000000}
    response = client.post("/ratings", json=payload)
    assert response.status_code == 201
    created_id = response.json()["id"]
    assert response.json()["rating"] == 5.0

    assert client.get(f"/ratings/{created_id}").status_code == 200


def test_update_rating(client, seed_data):
    payload = {"userId": 1, "movieId": 1, "rating": 2.5, "timestamp": 1700000001}
    response = client.put("/ratings/1", json=payload)
    assert response.status_code == 200

    check = client.get("/ratings/1").json()
    assert check["rating"] == 2.5
    assert check["timestamp"] == 1700000001
    assert client.put("/ratings/999", json=payload).status_code == 404


def test_delete_rating(client, seed_data):
    response = client.delete("/ratings/1")
    assert response.status_code == 200
    assert client.get("/ratings/1").status_code == 404
    assert len(client.get("/ratings").json()) == 1


# ==========================================
# TESTY: TAGS
# ==========================================
def test_get_tags_list(client, seed_data):
    response = client.get("/tags")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_tag_item_and_not_found(client, seed_data):
    res_ok = client.get("/tags/1")
    assert res_ok.status_code == 200
    assert res_ok.json()["tag"] == "pixar"

    assert client.get("/tags/999").status_code == 404


def test_create_tag(client, seed_data):
    payload = {"userId": 3, "movieId": 2, "tag": "adventure", "timestamp": 1700000500}
    response = client.post("/tags", json=payload)
    assert response.status_code == 201
    created_id = response.json()["id"]
    assert response.json()["tag"] == "adventure"

    assert client.get(f"/tags/{created_id}").status_code == 200


def test_update_tag(client, seed_data):
    payload = {
        "userId": 2,
        "movieId": 1,
        "tag": "disney-pixar",
        "timestamp": 1700000999,
    }
    response = client.put("/tags/1", json=payload)
    assert response.status_code == 200

    check = client.get("/tags/1").json()
    assert check["tag"] == "disney-pixar"
    assert client.put("/tags/999", json=payload).status_code == 404


def test_delete_tag(client, seed_data):
    response = client.delete("/tags/1")
    assert response.status_code == 200
    assert client.get("/tags/1").status_code == 404
    assert len(client.get("/tags").json()) == 1
