import glob
import json
import os
import uuid
import aio_pika
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse

app = FastAPI()

RABBITMQ_URL = "amqp://guest:guest@localhost:8081/"
QUEUE_NAME = "image_tasks"
OUTPUT_DIR = "analyzed_images"

os.makedirs(OUTPUT_DIR, exist_ok=True)


@app.get("/analyze_img", status_code=202)
async def analyze_img(url: str = Query(..., description="Link do obrazu")):
    task_id = str(uuid.uuid4())
    message_payload = {"id": task_id, "url": url}

    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        await channel.declare_queue(QUEUE_NAME, durable=True)
        await channel.default_exchange.publish(
            aio_pika.Message(body=json.dumps(message_payload).encode("utf-8")),
            routing_key=QUEUE_NAME,
        )

    return {"status": "queued", "id": task_id, "url": url}


@app.get("/check")
def check_status(
    id: str = Query(..., description="ID zadania"),
    download: bool = Query(False, description="Ustaw true, aby pobrać gotowy plik"),
):
    # Szukamy w folderze pliku pasującego do wzorca: {id}-{number-of-people}.{ext}
    matching_files = glob.glob(os.path.join(OUTPUT_DIR, f"{id}-*.*"))

    if not matching_files:
        return {"id": id, "status": "processing_or_not_found"}

    filepath = matching_files[0]
    filename = os.path.basename(filepath)

    # Wyciągnięcie liczby osób z nazwy pliku: "{id}-{number-of-people}.{ext}"
    name_without_ext = os.path.splitext(filename)[0]
    people_count = int(name_without_ext.rsplit("-", 1)[1])

    if download:
        return FileResponse(filepath, filename=filename)

    return {
        "id": id,
        "status": "done",
        "people_count": people_count,
        "file": filename,
    }
