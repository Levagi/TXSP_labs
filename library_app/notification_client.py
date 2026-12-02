"""Отдельный консольный WebSocket-клиент уведомлений."""
import argparse
import asyncio
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from websockets.asyncio.client import connect

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


async def run(uri: str, token: str):
    url = f"{uri.rstrip('/')}/ws?token={token}"
    logging.info("Подключение к Notification Service: %s", uri)
    async with connect(url, ping_interval=20, ping_timeout=20) as websocket:
        logging.info("WebSocket подключён. Ожидание уведомлений...")
        async for raw_message in websocket:
            try:
                notification = json.loads(raw_message)
                print("\n========== УВЕДОМЛЕНИЕ ==========")
                print(notification.get("message", raw_message))
                print(f"Тип события: {notification.get('event_type')}")
                print(f"ID выдачи: {notification.get('loan_id')}")
                print("=================================\n", flush=True)
            except json.JSONDecodeError:
                logging.warning("Получено некорректное сообщение: %s", raw_message)


def main():
    parser = argparse.ArgumentParser(description="Клиент уведомлений библиотеки")
    parser.add_argument("--token", default=os.getenv("JWT_TOKEN"),
                        help="JWT пользователя (или переменная JWT_TOKEN)")
    parser.add_argument("--url", default=os.getenv("NOTIFICATION_WS_URL", "ws://127.0.0.1:8001"),
                        help="Адрес Notification Service")
    args = parser.parse_args()
    if not args.token:
        parser.error("Передайте --token или задайте JWT_TOKEN")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [Client] %(message)s")
    try:
        asyncio.run(run(args.url, args.token))
    except KeyboardInterrupt:
        print("\nКлиент остановлен.")


if __name__ == "__main__":
    main()
