from fastapi import FastAPI
import json
import uuid
import aio_pika
import sqlite3

app = FastAPI()
RABBITMQ_URL = "amqp://guest:guest@localhost:8081/"
QUEUE_NAME = "image_tasks"
DB_FILE = "wyniki.db"


def get_db():
    conn = sqlite3.connect(DB_FILE, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            url TEXT PRIMARY KEY,
            status TEXT,
            people_count INTEGER
        )
        """)
    return conn


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/analyze_img/{link:path}")
async def analyze_img(link: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE url = ?", (link,)).fetchone()
        if row:
            return dict(row)

        conn.execute("INSERT INTO tasks (url, status) VALUES (?, ?)", (link, "queued"))

    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        await channel.declare_queue(QUEUE_NAME, durable=True)
        await channel.default_exchange.publish(
            aio_pika.Message(body=link.encode()),
            routing_key=QUEUE_NAME,
        )

    return {"url": link, "status": "queued", "people_count": None}
