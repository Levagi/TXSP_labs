from concurrent import futures
import grpc
from library_app.grpc_recommendation_service import RecommendationService
from library_app.proto import recommendations_pb2 as pb2
from library_app.proto import recommendations_pb2_grpc as pb2_grpc

def test_request_through_grpc_stub():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
    pb2_grpc.add_RecommendationServiceServicer_to_server(RecommendationService(), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    try:
        with grpc.insecure_channel(f"127.0.0.1:{port}") as channel:
            stub = pb2_grpc.RecommendationServiceStub(channel)
            request = pb2.RecommendBooksRequest(reader_id=12, limit=3)
            request.preferred_author_names.append("Александр Пушкин")
            request.candidates.add(book_id=25, title="Книга", author_names=["Александр Пушкин"])
            response = stub.RecommendBooks(request, timeout=2)
            assert response.reader_id == 12
            assert len(response.recommendations) == 1
            assert response.recommendations[0].book_id == 25
    finally:
        server.stop(0).wait()
