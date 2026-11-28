"""Серверная реализация protobuf-интерфейса рекомендаций."""
import logging
import grpc
from . import recommendation_logic
from .proto import recommendations_pb2 as pb2
from .proto import recommendations_pb2_grpc as pb2_grpc

logger = logging.getLogger(__name__)

class RecommendationService(pb2_grpc.RecommendationServiceServicer):
    def RecommendBooks(self, request, context):
        logger.info(
            "Получен запрос рекомендаций: reader_id=%s, candidates=%s", request.reader_id, len(request.candidates))

        try:
            recommendations = (recommendation_logic.make_recommendations(request))
        except ValueError as exc:context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        for recommendation in recommendations:
            logger.info("Отправка рекомендации: book_id=%s", recommendation.book_id)
            yield recommendation
