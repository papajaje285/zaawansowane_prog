from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import JSON, Column, Integer, String, create_engine, select
from sqlalchemy.orm import Session, declarative_base, sessionmaker

SQLALCHEMY_DATABASE_URL = "sqlite:///./baza.db"
SECRET_KEY = "oscypek"
ALGORITHM = "HS256"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    roles = Column(JSON, nullable=False, default=list)


Base.metadata.create_all(bind=engine)


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"), hashed_password.encode("utf-8")
    )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_default_admin():
    with SessionLocal() as db:
        existing_admin = db.execute(
            select(User).where(User.username == "admin")
        ).scalar_one_or_none()
        if not existing_admin:
            admin_user = User(
                username="admin",
                hashed_password=hash_password("admin123"),
                roles=["ROLE_ADMIN"],
            )
            db.add(admin_user)
            db.commit()


init_default_admin()


class LoginData(BaseModel):
    username: str
    password: str


class UserCreate(BaseModel):
    username: str
    password: str
    roles: list[str] = ["ROLE_USER"]


class UserResponse(BaseModel):
    id: int
    username: str
    roles: list[str]

    model_config = {"from_attributes": True}


security = HTTPBearer()


def get_current_user_payload(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )


def require_admin(payload: dict = Depends(get_current_user_payload)) -> dict:
    roles = payload.get("roles", [])
    if "ROLE_ADMIN" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required (ROLE_ADMIN)",
        )
    return payload


# --- APLIKACJA FASTAPI I ENDPOINTY ---
app = FastAPI(title="Users & JWT Auth API")


@app.post("/login")
def login(data: LoginData, db: Session = Depends(get_db)):
    user = db.execute(
        select(User).where(User.username == data.username)
    ).scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.username,
        "user_id": user.id,
        "roles": user.roles,
        "iat": now,
        "exp": now + timedelta(hours=1),
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}


@app.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_in: UserCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_admin),
):
    existing_user = db.execute(
        select(User).where(User.username == user_in.username)
    ).scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered",
        )

    new_user = User(
        username=user_in.username,
        hashed_password=hash_password(user_in.password),
        roles=user_in.roles,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.get("/user_details")
def get_user_details(payload: dict = Depends(get_current_user_payload)):
    return {
        "username": payload.get("sub"),
        "user_id": payload.get("user_id"),
        "roles": payload.get("roles", []),
        "exp": payload.get("exp"),
    }