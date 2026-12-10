"""Notification Service: RabbitMQ consumer и WebSocket-сервер."""
import asyncio
import json
import logging
import os
from pathlib import Path
from contextlib import asynccontextmanager

import aio_pika
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from .security import decode_user_id

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

logger = logging.getLogger("notification")


class ConnectionManager:
    def __init__(self):
        self.connections: dict[int, set[WebSocket]] = {}

    async def connect(self, reader_id: int, websocket: WebSocket):
        await websocket.accept()
        self.connections.setdefault(reader_id, set()).add(websocket)
        logger.info("WebSocket подключён: reader_id=%s, clients=%s",
                    reader_id, len(self.connections[reader_id]))

    def disconnect(self, reader_id: int, websocket: WebSocket):
        clients = self.connections.get(reader_id)
        if clients is not None:
            clients.discard(websocket)
            if not clients:
                self.connections.pop(reader_id, None)
        logger.info("WebSocket отключён: reader_id=%s", reader_id)

    async def send_to_reader(self, reader_id: int, notification: dict):
        clients = tuple(self.connections.get(reader_id, ()))
        if not clients:
            logger.info("Нет подключённых клиентов: reader_id=%s", reader_id)
            return
        payload = json.dumps(notification, ensure_ascii=False)
        results = await asyncio.gather(
            *(client.send_text(payload) for client in clients),
            return_exceptions=True,
        )
        for client, result in zip(clients, results):
            if isinstance(result, Exception):
                logger.warning("Ошибка отправки WebSocket reader_id=%s: %s",
                               reader_id, result)
                self.disconnect(reader_id, client)
        logger.info("Уведомление отправлено: reader_id=%s, clients=%s",
                    reader_id, len(clients))


manager = ConnectionManager()


def format_notification(event: dict) -> dict:
    event_type = event.get("event_type")
    title = event.get("book_title", "Книга")
    if event_type == "book.issued":
        message = f'Вам выдана книга «{title}». Вернуть до: {event.get("due_date", "не указано")}.'
    elif event_type == "book.returned":
        message = f'Книга «{title}» успешно возвращена в библиотеку.'
    else:
        raise ValueError(f"Неизвестный тип события: {event_type}")
    return {
        "event_id": event.get("event_id"),
        "event_type": event_type,
        "message": message,
        "loan_id": event.get("loan_id"),
        "book_id": event.get("book_id"),
        "occurred_at": event.get("occurred_at"),
    }


async def consume_events():
    url = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/%2F")
    queue_name = os.getenv("RABBITMQ_QUEUE", "notification.events")
    while True:
        try:
            logger.info("Подключение к RabbitMQ: queue=%s", queue_name)
            connection = await aio_pika.connect_robust(url)
            async with connection:
                channel = await connection.channel()
                await channel.set_qos(prefetch_count=20)
                queue = await channel.declare_queue(queue_name, durable=True)
                logger.info("Ожидание событий RabbitMQ: queue=%s", queue_name)
                async with queue.iterator() as queue_iter:
                    async for message in queue_iter:
                        async with message.process(requeue=False):
                            try:
                                event = json.loads(message.body.decode("utf-8"))
                                reader_id = int(event["reader_id"])
                                if reader_id <= 0:
                                    raise ValueError("reader_id должен быть положительным")
                                notification = format_notification(event)
                                logger.info("Получено событие: type=%s, reader_id=%s",
                                            event.get("event_type"), reader_id)
                                await manager.send_to_reader(reader_id, notification)
                            except (ValueError, KeyError, TypeError, json.JSONDecodeError):
                                logger.exception("Некорректное событие RabbitMQ; сообщение отброшено")
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Соединение с RabbitMQ потеряно; повтор через 5 секунд")
            await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(consume_events(), name="rabbitmq-consumer")
    logger.info("Notification Service запущен")
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        logger.info("Notification Service остановлен")


app = FastAPI(title="Library Notification Service", lifespan=lifespan)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008, reason="JWT token is required")
        return
    try:
        reader_id = decode_user_id(token)
    except Exception:
        await websocket.close(code=1008, reason="Invalid JWT token")
        return

    await manager.connect(reader_id, websocket)
    try:
        # Соединение остаётся открытым; клиенту не требуется отправлять сообщения.
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(reader_id, websocket)


if __name__ == "__main__":
    import uvicorn
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s [Notification] %(message)s",
    )
    uvicorn.run("library_app.notification_service:app",
                host=os.getenv("NOTIFICATION_HOST", "0.0.0.0"),
                port=int(os.getenv("NOTIFICATION_PORT", "8001")))
