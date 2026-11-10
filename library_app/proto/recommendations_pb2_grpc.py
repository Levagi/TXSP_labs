"""gRPC client and server bindings for RecommendationService."""
import grpc

from . import recommendations_pb2 as recommendations__pb2


class RecommendationServiceStub:
    """Client stub for the RecommendationService RPC interface."""

    def __init__(self, channel):
        self.RecommendBooks = channel.unary_unary(
            "/library.recommendations.v1.RecommendationService/RecommendBooks",
            request_serializer=recommendations__pb2.RecommendBooksRequest.SerializeToString,
            response_deserializer=recommendations__pb2.RecommendBooksResponse.FromString,
        )


class RecommendationServiceServicer:
    """Base class for the RecommendationService server implementation."""

    def RecommendBooks(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details("Method not implemented")
        raise NotImplementedError("RecommendBooks must be implemented")


def add_RecommendationServiceServicer_to_server(servicer, server):
    rpc_method_handlers = {
        "RecommendBooks": grpc.unary_unary_rpc_method_handler(
            servicer.RecommendBooks,
            request_deserializer=recommendations__pb2.RecommendBooksRequest.FromString,
            response_serializer=recommendations__pb2.RecommendBooksResponse.SerializeToString,
        ),
    }
    generic_handler = grpc.method_handlers_generic_handler(
        "library.recommendations.v1.RecommendationService", rpc_method_handlers
    )
    server.add_generic_rpc_handlers((generic_handler,))
