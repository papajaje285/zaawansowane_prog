from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import Column, Float, Integer, String, create_engine, select
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from typing import Optional
from pydantic import BaseModel

Base = declarative_base()
engine = create_engine("sqlite:///./baza.db", echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

app = FastAPI()


class Movies(Base):

    __tablename__ = "Movies"

    movieId = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    genres = Column(String)


class Links(Base):
    __tablename__ = "Links"

    movieId = Column(Integer, primary_key=True)
    imdbId = Column(String)
    tmdbId = Column(String)


class Ratings(Base):
    __tablename__ = "Ratings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    userId = Column(Integer)
    movieId = Column(Integer)
    rating = Column(Float)
    timestamp = Column(Integer)


class Tags(Base):
    __tablename__ = "Tags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    userId = Column(Integer)
    movieId = Column(Integer)
    tag = Column(String)
    timestamp = Column(Integer)


Base.metadata.create_all(bind=engine)


# --- SCHEMATY PYDANTIC (Request / Response) ---
class MovieCreate(BaseModel):
    title: str
    genres: str


class MovieUpdate(BaseModel):
    title: str
    genres: str


class LinkCreate(BaseModel):
    movieId: int
    imdbId: str
    tmdbId: str


class LinkUpdate(BaseModel):
    imdbId: str
    tmdbId: str


class RatingCreate(BaseModel):
    userId: int
    movieId: int
    rating: float
    timestamp: int


class RatingUpdate(BaseModel):
    userId: int
    movieId: int
    rating: float
    timestamp: int


class TagCreate(BaseModel):
    userId: int
    movieId: int
    tag: str
    timestamp: int


class TagUpdate(BaseModel):
    userId: int
    movieId: int
    tag: str
    timestamp: int


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def read_root():
    return {"Hello": "World"}


# ==========================================
# endpointy


@app.get("/movies")
def get_movies(db: Session = Depends(get_db)):
    return db.execute(select(Movies)).scalars().all()


@app.get("/movies/{movie_id}")
def get_movie(movie_id: int, db: Session = Depends(get_db)):
    movie = db.get(Movies, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


@app.post("/movies", status_code=201)
def create_movie(movie_in: MovieCreate, db: Session = Depends(get_db)):
    movie = Movies(**movie_in.model_dump())
    db.add(movie)
    db.commit()
    db.refresh(movie)
    return movie


@app.put("/movies/{movie_id}")
def update_movie(movie_id: int, movie_in: MovieUpdate, db: Session = Depends(get_db)):
    movie = db.get(Movies, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    movie.title = movie_in.title
    movie.genres = movie_in.genres
    db.commit()
    db.refresh(movie)
    return movie


@app.delete("/movies/{movie_id}")
def delete_movie(movie_id: int, db: Session = Depends(get_db)):
    movie = db.get(Movies, movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    db.delete(movie)
    db.commit()
    return {"detail": "Movie deleted", "movieId": movie_id}


@app.get("/links")
def get_links(db: Session = Depends(get_db)):
    return db.execute(select(Links)).scalars().all()


@app.get("/links/{movie_id}")
def get_link(movie_id: int, db: Session = Depends(get_db)):
    link = db.get(Links, movie_id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    return link


@app.post("/links", status_code=201)
def create_link(link_in: LinkCreate, db: Session = Depends(get_db)):
    if db.get(Links, link_in.movieId):
        raise HTTPException(
            status_code=400, detail="Link with this movieId already exists"
        )
    link = Links(**link_in.model_dump())
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


@app.put("/links/{movie_id}")
def update_link(movie_id: int, link_in: LinkUpdate, db: Session = Depends(get_db)):
    link = db.get(Links, movie_id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    link.imdbId = link_in.imdbId
    link.tmdbId = link_in.tmdbId
    db.commit()
    db.refresh(link)
    return link


@app.delete("/links/{movie_id}")
def delete_link(movie_id: int, db: Session = Depends(get_db)):
    link = db.get(Links, movie_id)
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    db.delete(link)
    db.commit()
    return {"detail": "Link deleted", "movieId": movie_id}


@app.get("/ratings")
def get_ratings(db: Session = Depends(get_db)):
    return db.execute(select(Ratings)).scalars().all()


@app.get("/ratings/{rating_id}")
def get_rating(rating_id: int, db: Session = Depends(get_db)):
    rating = db.get(Ratings, rating_id)
    if not rating:
        raise HTTPException(status_code=404, detail="Rating not found")
    return rating


@app.post("/ratings", status_code=201)
def create_rating(rating_in: RatingCreate, db: Session = Depends(get_db)):
    rating = Ratings(**rating_in.model_dump())
    db.add(rating)
    db.commit()
    db.refresh(rating)
    return rating


@app.put("/ratings/{rating_id}")
def update_rating(
    rating_id: int, rating_in: RatingUpdate, db: Session = Depends(get_db)
):
    rating = db.get(Ratings, rating_id)
    if not rating:
        raise HTTPException(status_code=404, detail="Rating not found")
    rating.userId = rating_in.userId
    rating.movieId = rating_in.movieId
    rating.rating = rating_in.rating
    rating.timestamp = rating_in.timestamp
    db.commit()
    db.refresh(rating)
    return rating


@app.delete("/ratings/{rating_id}")
def delete_rating(rating_id: int, db: Session = Depends(get_db)):
    rating = db.get(Ratings, rating_id)
    if not rating:
        raise HTTPException(status_code=404, detail="Rating not found")
    db.delete(rating)
    db.commit()
    return {"detail": "Rating deleted", "id": rating_id}


@app.get("/tags")
def get_tags(db: Session = Depends(get_db)):
    return db.execute(select(Tags)).scalars().all()


@app.get("/tags/{tag_id}")
def get_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = db.get(Tags, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    return tag


@app.post("/tags", status_code=201)
def create_tag(tag_in: TagCreate, db: Session = Depends(get_db)):
    tag = Tags(**tag_in.model_dump())
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return tag


@app.put("/tags/{tag_id}")
def update_tag(tag_id: int, tag_in: TagUpdate, db: Session = Depends(get_db)):
    tag = db.get(Tags, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    tag.userId = tag_in.userId
    tag.movieId = tag_in.movieId
    tag.tag = tag_in.tag
    tag.timestamp = tag_in.timestamp
    db.commit()
    db.refresh(tag)
    return tag


@app.delete("/tags/{tag_id}")
def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = db.get(Tags, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    db.delete(tag)
    db.commit()
    return {"detail": "Tag deleted", "id": tag_id}
