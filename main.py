from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import JSON, Column, Integer, String, create_engine, select
from sqlalchemy.orm import Session, declarative_base

app = FastAPI()

SECRET_KEY = "b" * 32
ALGORITHM = "HS256"

# 1. Konfiguracja bazy danych SQLite (tak samo jak w poprzednim zadaniu)
engine = create_engine("sqlite:///./baza.db", connect_args={"check_same_thread": False})
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, unique=True)
    password = Column(String)
    roles = Column(JSON)  # np. ["ROLE_USER"] lub ["ROLE_ADMIN"]


# Tworzymy tabele w bazie
Base.metadata.create_all(bind=engine)


# Dodajemy domyślnego admina na start (jeśli jeszcze go nie ma w bazie)
with Session(engine) as session:
    admin = session.execute(
        select(User).where(User.username == "admin")
    ).scalar_one_or_none()
    if admin is None:
        hashed = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode("utf-8")
        nowy_admin = User(username="admin", password=hashed, roles=["ROLE_ADMIN"])
        session.add(nowy_admin)
        session.commit()


# 2. Modele danych przychodzących w JSON (Pydantic)
class LoginData(BaseModel):
    username: str
    password: str


class NewUser(BaseModel):
    username: str
    password: str
    roles: list[str] = ["ROLE_USER"]


# 3. Prosta funkcja pomocnicza do sprawdzania tokena z nagłówka
def sprawdz_token(authorization: str | None) -> dict:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401, detail="Brak tokena w nagłówku Authorization"
        )

    # Wyciągamy sam token po słowie "Bearer "
    token = authorization.split(" ")[1]

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token wygasł")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Nieprawidłowy token")


# 4. Endpointy
@app.post("/login")
def login(data: LoginData):
    with Session(engine) as session:
        user = session.execute(
            select(User).where(User.username == data.username)
        ).scalar_one_or_none()

        # Sprawdzamy czy user istnieje i czy hasło się zgadza
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        is_password_ok = bcrypt.checkpw(
            data.password.encode("utf-8"), user.password.encode("utf-8")
        )
        if not is_password_ok:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        # Tworzymy token JWT z rolami użytkownika
        payload = {
            "sub": user.username,
            "roles": user.roles,
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        }
        token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

        return {"access_token": token, "token_type": "bearer"}


@app.post("/users", status_code=201)
def create_user(new_user: NewUser, authorization: str | None = Header(default=None)):
    # Krok 1: Sprawdzamy czy token jest poprawny
    payload = sprawdz_token(authorization)

    # Krok 2: Sprawdzamy czy użytkownik ma rolę ROLE_ADMIN
    if "ROLE_ADMIN" not in payload.get("roles", []):
        raise HTTPException(
            status_code=403, detail="Tylko admin może dodawać użytkowników"
        )

    # Krok 3: Zapisujemy nowego użytkownika w bazie
    with Session(engine) as session:
        istniejacy = session.execute(
            select(User).where(User.username == new_user.username)
        ).scalar_one_or_none()
        if istniejacy is not None:
            raise HTTPException(status_code=400, detail="Taki użytkownik już istnieje")

        hashed_pw = bcrypt.hashpw(
            new_user.password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")
        user_do_bazy = User(
            username=new_user.username,
            password=hashed_pw,
            roles=new_user.roles,
        )
        session.add(user_do_bazy)
        session.commit()
        session.refresh(user_do_bazy)

        return {
            "id": user_do_bazy.id,
            "username": user_do_bazy.username,
            "roles": user_do_bazy.roles,
        }


@app.get("/user_details")
def user_details(authorization: str | None = Header(default=None)):
    # Sprawdzamy token i zwracamy dane zapisane w jego payloadzie
    payload = sprawdz_token(authorization)

    return {
        "username": payload["sub"],
        "roles": payload["roles"],
        "exp": payload["exp"],
    }
