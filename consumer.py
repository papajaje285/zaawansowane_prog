import json
import pika

QUEUE_NAME = "tasks"

connection = pika.BlockingConnection(
    pika.ConnectionParameters(host="127.0.0.1", port=5672)
)
channel = connection.channel()
channel.queue_declare(queue=QUEUE_NAME, durable=True)
channel.basic_qos(prefetch_count=1)


def callback(ch, method, properties, body):
    data = json.loads(body)
    task_id = data["task_id"]

    print(task_id)
    connection.sleep(30)
    ch.basic_ack(delivery_tag=method.delivery_tag)


channel.basic_consume(queue=QUEUE_NAME, on_message_callback=callback, auto_ack=False)

try:
    channel.start_consuming()
except KeyboardInterrupt:
    print("Zatrzymywanie...")
    channel.stop_consuming()

connection.close()
