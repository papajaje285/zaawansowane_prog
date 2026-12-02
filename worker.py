import asyncio
import os
import sqlite3
import aio_pika
import cv2
import httpx
import numpy as np

RABBITMQ_URL = "amqp://guest:guest@localhost:8081/"
QUEUE_NAME = "image_tasks"
DB_FILE = "wyniki.db"
PID = os.getpid()

hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def update_task(url: str, status: str, people_count=None):
    with sqlite3.connect(DB_FILE, timeout=10) as conn:
        conn.execute(
            """
            INSERT INTO tasks (url, status, people_count)
            VALUES (?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                status = excluded.status,
                people_count = excluded.people_count
            """,
            (url, status, people_count),
        )


def analyze_url(link: str) -> int:
    with httpx.Client(follow_redirects=True, timeout=10.0) as client:
        response = client.get(link)
        response.raise_for_status()

    image_array = np.frombuffer(response.content, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    max_width = 1000
    if image.shape[1] > max_width:
        scale = max_width / image.shape[1]
        image = cv2.resize(image, (0, 0), fx=scale, fy=scale)

    boxes, _ = hog.detectMultiScale(image, winStride=(4, 4), padding=(8, 8), scale=1.05)
    return len(boxes)


async def on_message(message: aio_pika.IncomingMessage):
    async with message.process():  # Automatyczne ACK po wyjściu z bloku
        link = message.body.decode()
        try:
            update_task(link, "processing")
            # Uruchomienie blokującego OpenCV w osobnym wątku, żeby nie blokować heartbeatów
            count = await asyncio.to_thread(analyze_url, link)
            update_task(link, "done", people_count=count)
            print(f"[Worker {PID}] Task: {link} -> found: {count}")
        except Exception as e:
            update_task(link, "error")
            print(f"[Worker {PID}] Błąd: {link} -> {e}")


async def main():
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        queue = await channel.declare_queue(QUEUE_NAME, durable=True)
        await queue.consume(on_message)

        print(f"[Worker {PID}] ready")
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n[Worker {PID}] Zamykanie...")
