from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import JSON, Column, Integer, String, create_engine, select
from sqlalchemy.orm import Session, declarative_base

app = FastAPI()

SECRET_KEY = "b" * 32
ALGORITHM = "HS256"

engine = create_engine("sqlite:///./baza.db", connect_args={"check_same_thread": False})
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, unique=True)
    password = Column(String)
    roles = Column(JSON)


Base.metadata.create_all(bind=engine)


with Session(engine) as session:
    admin = session.execute(
        select(User).where(User.username == "admin")
    ).scalar_one_or_none()
    if admin is None:
        hashed = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode("utf-8")
        nowy_admin = User(username="admin", password=hashed, roles=["ROLE_ADMIN"])
        session.add(nowy_admin)
        session.commit()


class LoginData(BaseModel):
    username: str
    password: str


class NewUser(BaseModel):
    username: str
    password: str
    roles: list[str] = ["ROLE_USER"]


security = HTTPBearer()


def sprawdz_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    token = credentials.credentials

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token wygasł")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Nieprawidłowy token")


@app.post("/login")
def login(data: LoginData):
    with Session(engine) as session:
        user = session.execute(
            select(User).where(User.username == data.username)
        ).scalar_one_or_none()

        if user is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        is_password_ok = bcrypt.checkpw(
            data.password.encode("utf-8"), user.password.encode("utf-8")
        )
        if not is_password_ok:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        payload = {
            "sub": user.username,
            "roles": user.roles,
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        }
        token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

        return {"access_token": token, "token_type": "bearer"}


@app.post("/users", status_code=201)
def create_user(new_user: NewUser, payload: dict = Depends(sprawdz_token)):
    if "ROLE_ADMIN" not in payload.get("roles", []):
        raise HTTPException(
            status_code=403, detail="Tylko admin może dodawać użytkowników"
        )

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
def user_details(payload: dict = Depends(sprawdz_token)):
    return {
        "username": payload["sub"],
        "roles": payload["roles"],
        "exp": payload["exp"],
    }
