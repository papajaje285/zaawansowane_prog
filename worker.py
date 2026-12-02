import asyncio
import json
import os
from urllib.parse import urlparse
import aio_pika
import cv2
import httpx
import numpy as np

RABBITMQ_URL = "amqp://guest:guest@localhost:8081/"
QUEUE_NAME = "image_tasks"
OUTPUT_DIR = "analyzed_images"
PID = os.getpid()

os.makedirs(OUTPUT_DIR, exist_ok=True)

hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def get_extension_from_url(url: str) -> str:
    path = urlparse(url).path
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    return ext if ext in {"jpg", "jpeg", "png", "webp"} else "jpg"


def process_and_save_image(task_id: str, url: str) -> str:
    with httpx.Client(follow_redirects=True, timeout=10.0) as client:
        response = client.get(url)
        response.raise_for_status()

    image_array = np.frombuffer(response.content, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Niepoprawny plik graficzny")

    max_width = 1000
    if image.shape[1] > max_width:
        scale = max_width / image.shape[1]
        image = cv2.resize(image, (0, 0), fx=scale, fy=scale)

    boxes, _ = hog.detectMultiScale(
        image, winStride=(4, 4), padding=(8, 8), scale=1.05
    )

    # Rysowanie ramek na zdjęciu ("Analyzed image" ze schematu)
    for x, y, w, h in boxes:
        cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)

    people_count = len(boxes)
    ext = get_extension_from_url(url)

    # Format nazwy pliku zgodny ze schematem: {id}-{number-of-people}.{image-extension}
    filename = f"{task_id}-{people_count}.{ext}"
    output_path = os.path.join(OUTPUT_DIR, filename)

    cv2.imwrite(output_path, image)
    return filename


async def on_message(message: aio_pika.IncomingMessage):
    async with message.process():
        data = json.loads(message.body.decode("utf-8"))
        task_id = data["id"]
        url = data["url"]

        try:
            saved_file = await asyncio.to_thread(process_and_save_image, task_id, url)
            print(f"[Worker {PID}] Zapisano: {saved_file}")
        except Exception as e:
            print(f"[Worker {PID}] Błąd dla {task_id}: {e}")


async def main():
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        queue = await channel.declare_queue(QUEUE_NAME, durable=True)
        await queue.consume(on_message)

        print(f"[Worker {PID}] Gotowy na zadania... (Ctrl+C aby wyjść)")
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n[Worker {PID}] Zamykanie...")