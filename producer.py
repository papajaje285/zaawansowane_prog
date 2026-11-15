import json
import pika

connection = pika.BlockingConnection(
    pika.ConnectionParameters(host="127.0.0.1", port=5672)
)
channel = connection.channel()

QUEUE_NAME = "tasks"

channel.queue_declare(queue=QUEUE_NAME, durable=True)

for i in range(0, 100):
    payload = {
        "task_id": i,
        "status": "pending",
    }

    channel.basic_publish(
        exchange="",
        routing_key=QUEUE_NAME,
        body=json.dumps(payload),
        properties=pika.BasicProperties(
            delivery_mode=2,  # 2 = wiadomość trwała (zapisywana na dysk)
            content_type="application/json",
        ),
    )
connection.close()
