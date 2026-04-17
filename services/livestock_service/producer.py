import pika
import json
from models import DailyLogEvent
import os

RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "rabbitmq")
EXCHANGE_NAME = 'poultry_events'
RABBITMQ_USER = os.environ.get("RABBITMQ_USER", "user")
RABBITMQ_PASS = os.environ.get("RABBITMQ_PASS", "password")

def publish_to_rabbitmq(event: DailyLogEvent):
    connection = None
    try:
        credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
        connection = pika.BlockingConnection(
            pika.ConnectionParameters(
                host=RABBITMQ_HOST,
                credentials=credentials,
                heartbeat=60
            )
        )
        channel = connection.channel()

        channel.exchange_declare(
            exchange=EXCHANGE_NAME,
            exchange_type='fanout',
            durable=True
        )

        message = event.model_dump_json()

        channel.basic_publish(
            exchange=EXCHANGE_NAME,
            routing_key='',
            body=message,
            properties=pika.BasicProperties(
                delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE  # Гарантує, що повідомлення не загубиться
            )
        )
        print(f" [x] Successfully published event: {event.event_type} (Log ID: {event.log_id})")

    except pika.exceptions.AMQPConnectionError as e:
        print(f" [!] ERROR: Could not connect to RabbitMQ at {RABBITMQ_HOST}. Event was NOT sent.")

    finally:
        if connection and not connection.is_closed:
            connection.close()