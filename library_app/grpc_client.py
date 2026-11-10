"""Фабрика gRPC-клиента для вызова из API Service."""
import os
import grpc
from .proto import recommendations_pb2_grpc


def create_recommendation_channel():
    address = os.getenv("GRPC_SERVER_ADDRESS", "127.0.0.1:50051")
    return grpc.insecure_channel(address)


def create_recommendation_stub(channel):
    return recommendations_pb2_grpc.RecommendationServiceStub(channel)
