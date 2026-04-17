import pika
import json
import time
import threading
import os
import asyncio
from models import DailyLogEvent, Recommendation
from sql_client import mssql_insert_recommendation, engine
from concurrent.futures import ThreadPoolExecutor

DB_EXECUTOR = ThreadPoolExecutor(max_workers=5)

RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "rabbitmq")
EXCHANGE_NAME = 'poultry_events'
QUEUE_NAME = 'ai_recommendation_queue'
RABBITMQ_USER = os.environ.get("RABBITMQ_USER", "user")
RABBITMQ_PASS = os.environ.get("RABBITMQ_PASS", "password")
def process_ai_logic(log_event: DailyLogEvent) -> Recommendation:

    metrics = log_event.metrics

    print("   [~] Running complex AI simulation (1.5s delay)...")
    time.sleep(1.5)

    rec_status = "OK"
    rec_message = "Показники в межах норми. Продовжуйте моніторинг."

    if metrics.get("temperature_celsius", 0) < 18.0:
        rec_status = "WARNING"
        rec_message = f"Температура ({metrics['temperature_celsius']}°C) занизька. Оптимально: 20-22°C."

    if metrics.get("mortality_count", 0) > 5:
        rec_status = "CRITICAL"
        rec_message = f"Виявлено високий падіж ({metrics['mortality_count']} голів). Необхідна термінова перевірка причин."

    if metrics.get("humidity_percent", 0) > 75.0:
        rec_status = "WARNING"
        rec_message = f"Висока вологість ({metrics['humidity_percent']}%). Це може призвести до проблем з дихальною системою."

    recommendation_to_insert = Recommendation(
        log_id=log_event.log_id,
        batch_id=log_event.batch_id,
        status=rec_status,
        message=rec_message
    )

    try:
        future = DB_EXECUTOR.submit(
            asyncio.run,
            mssql_insert_recommendation(recommendation_to_insert)
        )

        recommendation = future.result(timeout=10)
    except Exception as e:
        print(f" [DB ERROR] Failed to insert recommendation to MS SQL: {e}")
        raise

    return recommendation

def callback(ch, method, properties, body):
    try:
        data = json.loads(body)
        event = DailyLogEvent(**data)

        print(f"\n[CONSUMER] <- Received {event.event_type} for Log ID: {event.log_id}")

        recommendation = process_ai_logic(event)

        print(f"[CONSUMER] -> Recommendation generated (ID: {recommendation.id}, Status: {recommendation.status})")

        ch.basic_ack(delivery_tag=method.delivery_tag)

    except json.JSONDecodeError:
        print(f" [!] ERROR: Failed to decode JSON body: {body}. Rejecting message.")
        ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)  # Не повертати в чергу
    except Exception as e:
        print(f" [!] CRITICAL ERROR during processing: {e}. Returning to queue.")
        ch.basic_reject(delivery_tag=method.delivery_tag, requeue=True)  # Повернути в чергу для повторної спроби


def start_consumer():
    while True:
        try:
            credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
            connection = pika.BlockingConnection(
                pika.ConnectionParameters(
                    host=RABBITMQ_HOST,
                    credentials=credentials,  # <--- ПЕРЕДАЄМО ОБЛІКОВІ ДАНІ
                    heartbeat=60,
                    blocked_connection_timeout=300
                )
            )
            channel = connection.channel()

            channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='fanout', durable=True)
            channel.queue_declare(queue=QUEUE_NAME, exclusive=False, durable=True)
            channel.queue_bind(exchange=EXCHANGE_NAME, queue=QUEUE_NAME)

            channel.basic_qos(prefetch_count=1)

            channel.basic_consume(
                queue=QUEUE_NAME,
                on_message_callback=callback,
            )

            print(f' [*] AI Service connected to RabbitMQ and waiting for messages on {QUEUE_NAME}.')
            channel.start_consuming()

        except pika.exceptions.AMQPConnectionError as e:
            print(f" [!] RabbitMQ connection error: {e}. Retrying connection in 5 seconds...")
            time.sleep(5)
        except Exception as e:
            print(f" [!] Unexpected error in consumer thread: {e}")
            time.sleep(5)