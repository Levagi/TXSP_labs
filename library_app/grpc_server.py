"""Точка входа отдельного процесса gRPC Service."""
import logging
import os
from concurrent import futures
from pathlib import Path
import grpc
from dotenv import load_dotenv
from .grpc_recommendation_service import RecommendationService
from .proto import recommendations_pb2_grpc


def serve():
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(),
                        format="%(asctime)s %(levelname)s [gRPC] %(message)s")
    address = os.getenv("GRPC_BIND", "0.0.0.0:50051")
    workers = int(os.getenv("GRPC_MAX_WORKERS", "10"))
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=workers))
    recommendations_pb2_grpc.add_RecommendationServiceServicer_to_server(
        RecommendationService(), server)
    if server.add_insecure_port(address) == 0:
        raise RuntimeError(f"Не удалось открыть gRPC-адрес {address}")
    server.start()
    logging.info("Сервис рекомендаций запущен на %s", address)
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        logging.info("Остановка gRPC-сервиса")
        server.stop(grace=5).wait(timeout=5)

if __name__ == "__main__":
    serve()
