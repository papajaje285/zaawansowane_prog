from sqlalchemy import create_engine, ForeignKey
from sqlalchemy import Column, Date, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session
from sqlalchemy import Float
 
engine = create_engine('sqlite:///./baza.db', echo=True)
Base = declarative_base()
 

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

# this ultimately creates the database (if it does not exist)
Base.metadata.create_all(engine)

f= open("./database/movies.csv", "r")
movies = f.readlines()
f.close()

movies_list = []
for i in movies[1:]:
    dane = i.strip().split(",")
    movieId = dane[0]
    title = ",".join(dane[1:-1])
    genres = dane[-1]
    movie = Movies(int(movieId), title, genres)
    movies_list.append(movie)

f= open("./database/links.csv", "r")
links = f.readlines()
f.close()

links_list = []
for i in links[1:]:
    dane = i.strip().split(",")
    movieId = dane[0]
    imdbId = dane[1]
    tmdbId = dane[2]
    link = Links(int(movieId), imdbId, tmdbId)
    links_list.append(link)

f= open("./database/ratings.csv", "r")
ratings = f.readlines()
f.close()

ratings_list = []
for i in ratings[1:]:
    dane = i.strip().split(",")
    userId = dane[0]
    movieId = dane[1]
    rating = dane[2]
    timestamp = dane[3]
    rating_obj = Ratings(int(userId), int(movieId), float(rating), int(timestamp))
    ratings_list.append(rating_obj)

f= open("./database/tags.csv", "r")
tags = f.readlines()
f.close()

tags_list = []
for i in tags[1:]:
    dane = i.strip().split(",")
    userId = dane[0]
    movieId = dane[1]
    tag = dane[2:-1]
    tag = ",".join(tag)
    timestamp = dane[-1]
    tag_obj = Tags(int(userId), int(movieId), tag, int(timestamp))
    tags_list.append(tag_obj)

with Session(engine) as session:
     session.add_all(movies_list)
     session.add_all(links_list)
     session.add_all(ratings_list)
     session.add_all(tags_list)
     session.commit()
