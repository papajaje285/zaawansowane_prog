from fastapi import FastAPI

app = FastAPI()


class Movie:
    def __init__(self, movieId: int, title: str, genres: str):
        self.movieId = movieId
        self.title = title
        self.genres = genres


class Links:
    def __init__(self, movieId: int, imdbId: str, tmdbId: str):
        self.movieId = movieId
        self.imdbId = imdbId
        self.tmdbId = tmdbId


class Ratings:
    def __init__(self, userId: int, movieId: int, rating: float, timestamp: int):
        self.userId = userId
        self.movieId = movieId
        self.rating = rating
        self.timestamp = timestamp


class Tags:
    def __init__(self, userId: int, movieId: int, tag: str, timestamp: int):
        self.userId = userId
        self.movieId = movieId
        self.tag = tag
        self.timestamp = timestamp


movies_list = []
links_list = []
ratings_list = []
tags_list = []

f = open("./database/movies.csv", "r")
movies = f.readlines()
f.close()
for i in movies[1:]:
    dane = i.strip().split(",")
    movieId = dane[0]
    title = ",".join(dane[1:-1])
    genres = dane[-1]
    movie = Movie(int(movieId), title, genres)
    movies_list.append(movie)

f = open("./database/links.csv", "r")
links = f.readlines()
f.close()
for i in links[1:]:
    dane = i.strip().split(",")
    movieId = dane[0]
    imdbId = dane[1]
    tmdbId = dane[2]
    link = Links(int(movieId), imdbId, tmdbId)
    links_list.append(link)

f = open("./database/ratings.csv", "r")
ratings = f.readlines()
f.close()
for i in ratings[1:]:
    dane = i.strip().split(",")
    userId = dane[0]
    movieId = dane[1]
    rating = dane[2]
    timestamp = dane[3]
    rating = Ratings(int(userId), int(movieId), float(rating), int(timestamp))
    ratings_list.append(rating)

f = open("./database/tags.csv", "r")
tags = f.readlines()
f.close()
for i in tags[1:]:
    dane = i.strip().split(",")
    userId = dane[0]
    movieId = dane[1]
    tag = dane[2:-1]
    timestamp = dane[-1]
    tag = Tags(int(userId), int(movieId), ", ".join(tag), int(timestamp))
    tags_list.append(tag)

f = open("./database/tags.csv", "r")
tags = f.readlines()
f.close()
for i in tags[1:]:
    dane = i.strip().split(",")
    userId = dane[0]
    movieId = dane[1]
    tag = dane[2]
    timestamp = dane[3]
    tag = Tags(int(userId), int(movieId), tag, int(timestamp))
    tags_list.append(tag)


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
