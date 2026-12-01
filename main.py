from fastapi import FastAPI
from sqlalchemy import create_engine, ForeignKey
from sqlalchemy import Column, Date, Integer, String, Float, select
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session

Base = declarative_base()
engine = create_engine("sqlite:///./baza.db", echo=True)
session = Session(engine)

app = FastAPI()


class Movies(Base):
    
    __tablename__ = "Movies"
 
    movieId = Column(Integer, primary_key=True)
    title = Column(String) 
    genres = Column(String)

 
    
    def __init__(self, movieId, title, genres):
        self.movieId = movieId
        self.title = title
        self.genres = genres

class Links(Base):
    __tablename__ = "Links"
 
    movieId = Column(Integer, primary_key=True)
    imdbId = Column(String) 
    tmdbId = Column(String)

 
    
    def __init__(self, movieId, imdbId, tmdbId):
        self.movieId = movieId
        self.imdbId = imdbId
        self.tmdbId = tmdbId

class Ratings(Base):
    __tablename__ = "Ratings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    userId = Column(Integer)
    movieId = Column(Integer)
    rating = Column(Float) 
    timestamp = Column(Integer)

 
    
    def __init__(self, userId, movieId, rating, timestamp):
        self.userId = userId
        self.movieId = movieId
        self.rating = rating
        self.timestamp = timestamp

class Tags(Base):
    __tablename__ = "Tags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    userId = Column(Integer)
    movieId = Column(Integer)
    tag = Column(String) 
    timestamp = Column(Integer)

 
    
    def __init__(self, userId, movieId, tag, timestamp):
        self.userId = userId
        self.movieId = movieId
        self.tag = tag
        self.timestamp = timestamp


movies_list = session.execute(select(Movies)).scalars()
links_list = session.execute(select(Links)).scalars()
ratings_list = session.execute(select(Ratings)).scalars()
tags_list = session.execute(select(Tags)).scalars()

print(movies_list)


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/movies")
def get_movies():
    return [movie.__dict__ for movie in movies_list]


@app.get("/links")
def get_links():
    return [link.__dict__ for link in links_list]


@app.get("/ratings")
def get_ratings():
    return [rating.__dict__ for rating in ratings_list]


@app.get("/tags")
def get_tags():
    return [tag.__dict__ for tag in tags_list]
