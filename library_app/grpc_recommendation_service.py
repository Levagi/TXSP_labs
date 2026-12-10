"""Серверная реализация protobuf-интерфейса рекомендаций."""
import logging
import grpc
from sqlalchemy.exc import SQLAlchemyError
from .recommendation_logic import(DEFAULT_LIMIT, MAX_LIMIT, make_recommendations)
from .service import LibraryService, NotFoundError
from .proto import recommendations_pb2_grpc as pb2_grpc

logger = logging.getLogger(__name__)

class RecommendationService(pb2_grpc.RecommendationServiceServicer):
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def RecommendBooks(self, request, context):
        if request.reader_id <= 0:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "reader_id должен быть положительным")

        limit = request.limit or DEFAULT_LIMIT

        if not 1 <= limit <= MAX_LIMIT:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, f"limit должен находиться в диапазоне от 1 до {MAX_LIMIT}")

        logger.info("Получен запрос: reader_id=%s, limit=%s", request.reader_id, limit)

        try:
            with self.session_factory.begin() as session:
                service = LibraryService(session)

                history, available_books = (service.get_recommendation_data(request.reader_id ))

                logger.info("Получено из БД: выдач=%s, доступных книг=%s", len(history), len(available_books))

                recommendations = make_recommendations(history=history, available_books=available_books, limit=limit)

        except NotFoundError as exc:
            context.abort(grpc.StatusCode.NOT_FOUND, str(exc))
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))
        except SQLAlchemyError:
            logger.exception("Ошибка работы с БД")
            context.abort(grpc.StatusCode.INTERNAL, "Ошибка получения данных для рекомендаций")

        for recommendation in recommendations:
            if not context.is_active():
                return

            logger.info( "Отправка книги: id=%s, title=%s, score=%s", recommendation.book_id, recommendation.title,recommendation.score)

            yield recommendation

        logger.info("Поток завершён: reader_id=%s, рекомендаций=%s", request.reader_id, len(recommendations))
