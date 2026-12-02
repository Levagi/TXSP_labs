"""Публикация доменных событий API Service в RabbitMQ."""
import json
import logging
import os

import pika
from dotenv import load_dotenv
from pathlib import Path

logger = logging.getLogger(__name__)


def publish_event(event: dict) -> None:
    """Публикует событие в durable-очередь; вызывается после коммита БД."""
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    connection = None
    try:
        parameters = pika.URLParameters(
            os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/%2F")
        )
        parameters.heartbeat = 30
        connection = pika.BlockingConnection(parameters)
        channel = connection.channel()
        queue = os.getenv("RABBITMQ_QUEUE", "notification.events")
        channel.queue_declare(queue=queue, durable=True)
        channel.basic_publish(
            exchange="",
            routing_key=queue,
            body=json.dumps(event, ensure_ascii=False).encode("utf-8"),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
            ),
        )
        logger.info("Событие опубликовано в RabbitMQ: type=%s, event_id=%s",
                    event.get("event_type"), event.get("event_id"))
    except Exception:
        # Ошибка брокера не должна отменять уже завершённую операцию в БД.
        logger.exception("Не удалось опубликовать событие в RabbitMQ")
    finally:
        if connection is not None and connection.is_open:
            connection.close()
