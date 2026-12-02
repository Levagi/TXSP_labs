"""HTTP-обработчики: принимают DTO и вызывают существующий сервис."""
from datetime import date, datetime, timezone
from typing import Annotated
import logging
import grpc
from fastapi import APIRouter, BackgroundTasks, Path, Query, Response, Request, HTTPException
from .proto import recommendations_pb2 as pb2
from .dependencies import CurrentUser, ServiceDep, SessionDep
from .schemas import (RegisterIn, LoginIn, UserPatch, UserOut, TokenOut,
                      AuthorIn, AuthorOut, BookIn, BookPatch, BookOut,
                      LoanIn, LoanOut, AvailabilityOut)
from .security import authenticate, create_token
from .event_publisher import publish_event
from datetime import date, datetime, timezonetime, timezone
from uuid import uuid4

router = APIRouter()
logger = logging.getLogger(__name__)
ID = Annotated[int, Path(gt=0)]


@router.post('/register', response_model=UserOut, status_code=201, tags=['Вход'])
def register(data: RegisterIn, service: ServiceDep):
    return service.create_user(**data.model_dump())


@router.post('/login', response_model=TokenOut, tags=['Вход'])
def login(data: LoginIn, session: SessionDep):
    user = authenticate(session, data.email, data.password)
    return TokenOut(access_token=create_token(user))


@router.get('/users/me', response_model=UserOut, tags=['Пользователи'])
def me(user: CurrentUser):
    return user


@router.get('/users', response_model=list[UserOut], tags=['Пользователи'])
def users(user: CurrentUser, service: ServiceDep, email: str | None = None):
    return service.list_users(user.id, email)


@router.get('/users/{user_id}', response_model=UserOut, tags=['Пользователи'])
def get_user(user_id: ID, user: CurrentUser, service: ServiceDep):
    return service.get_user(user.id, user_id)


@router.patch('/users/{user_id}', response_model=UserOut, tags=['Пользователи'])
def update_user(user_id: ID, data: UserPatch, user: CurrentUser, service: ServiceDep):
    return service.update_user(user.id, user_id, **data.model_dump(exclude_unset=True))


@router.delete('/users/{user_id}', status_code=204, tags=['Пользователи'])
def delete_user(user_id: ID, user: CurrentUser, service: ServiceDep):
    service.delete_user(user.id, user_id)
    return Response(status_code=204)



@router.get('/authors', response_model=list[AuthorOut], tags=['Авторы'])
def authors(user: CurrentUser, service: ServiceDep):
    return service.list_authors()


@router.post('/authors', response_model=AuthorOut, status_code=201, tags=['Авторы'])
def create_author(data: AuthorIn, user: CurrentUser, service: ServiceDep):
    return service.create_author(user.id, data.full_name)


@router.get('/authors/{author_id}', response_model=AuthorOut, tags=['Авторы'])
def get_author(author_id: ID, user: CurrentUser, service: ServiceDep):
    return service.get_author(author_id)


@router.patch('/authors/{author_id}', response_model=AuthorOut, tags=['Авторы'])
def update_author(author_id: ID, data: AuthorIn, user: CurrentUser, service: ServiceDep):
    return service.update_author(user.id, author_id, data.full_name)


@router.delete('/authors/{author_id}', status_code=204, tags=['Авторы'])
def delete_author(author_id: ID, user: CurrentUser, service: ServiceDep):
    service.delete_author(user.id, author_id)
    return Response(status_code=204)


@router.get('/books', response_model=list[BookOut], tags=['Книги'])
def books(user: CurrentUser, service: ServiceDep, title: str | None = None,
          author: str | None = None, available_only: bool = False):
    return service.list_books(title, author, available_only)


@router.post('/books', response_model=BookOut, status_code=201, tags=['Книги'])
def create_book(data: BookIn, user: CurrentUser, service: ServiceDep):
    return service.create_book(user.id, **data.model_dump())


@router.get('/books/{book_id}', response_model=BookOut, tags=['Книги'])
def get_book(book_id: ID, user: CurrentUser, service: ServiceDep):
    return service.get_book(book_id)


@router.get('/books/{book_id}/availability', response_model=AvailabilityOut, tags=['Книги'])
def availability(book_id: ID, user: CurrentUser, service: ServiceDep):
    return AvailabilityOut(book_id=book_id, available=service.is_available(book_id))


@router.patch('/books/{book_id}', response_model=BookOut, tags=['Книги'])
def update_book(book_id: ID, data: BookPatch, user: CurrentUser, service: ServiceDep):
    return service.update_book(user.id, book_id, **data.model_dump(exclude_unset=True))


@router.delete('/books/{book_id}', status_code=204, tags=['Книги'])
def delete_book(book_id: ID, user: CurrentUser, service: ServiceDep):
    service.delete_book(user.id, book_id)
    return Response(status_code=204)


@router.get('/loans', response_model=list[LoanOut], tags=['Выдачи'])
def loans(user: CurrentUser, service: ServiceDep,
          reader_id: Annotated[int | None, Query(gt=0)] = None, active_only: bool = False):
    # Читатель без фильтра получает свои выдачи, библиотекарь — все.
    if reader_id is None and user.role == 'reader':
        reader_id = user.id
    return service.list_loans(user.id, reader_id, active_only)


@router.post('/loans', response_model=LoanOut, status_code=201, tags=['Выдачи'])
def issue(data: LoanIn, user: CurrentUser, service: ServiceDep,
          background_tasks: BackgroundTasks):
    loan = service.issue_book(user.id, **data.model_dump())
    event = {
        "event_id": str(uuid4()),
        "event_type": "book.issued",
        "reader_id": loan.reader_id,
        "loan_id": loan.id,
        "book_id": loan.book_id,
        "book_title": loan.book.title,
        "due_date": loan.due_date.isoformat(),
        "occurred_at": datetime.now(timezone.utc).isoformat(),
    }
    # BackgroundTasks запускается после завершения scope='function' зависимости БД,
    # следовательно, публикация выполняется после успешного коммита.
    background_tasks.add_task(publish_event, event)
    logger.info("Выдача оформлена: loan_id=%s, reader_id=%s", loan.id, loan.reader_id)
    return loan


@router.get('/loans/{loan_id}', response_model=LoanOut, tags=['Выдачи'])
def get_loan(loan_id: ID, user: CurrentUser, service: ServiceDep):
    return service.get_loan(user.id, loan_id)


@router.patch('/loans/{loan_id}/return', response_model=LoanOut, tags=['Выдачи'])
def return_book(loan_id: ID, user: CurrentUser, service: ServiceDep,
                background_tasks: BackgroundTasks):
    loan = service.return_book(user.id, loan_id)
    event = {
        "event_id": str(uuid4()),
        "event_type": "book.returned",
        "reader_id": loan.reader_id,
        "loan_id": loan.id,
        "book_id": loan.book_id,
        "book_title": loan.book.title,
        "occurred_at": datetime.now(timezone.utc).isoformat(),
    }
    background_tasks.add_task(publish_event, event)
    logger.info("Возврат оформлен: loan_id=%s, reader_id=%s", loan.id, loan.reader_id)
    return loan


@router.get('/recommendations', tags=['Рекомендации'])
def recommendations(
    request: Request,
    user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=50)] = 5,
):
    """Рекомендует доступные книги на основании истории выдач текущего пользователя."""
    grpc_request = pb2.RecommendBooksRequest(reader_id=user.id, limit=limit)

    logger.info("Запрос рекомендаций через gRPC: reader_id=%s", user.id)

    try:
        stream = (request.app.state.recommendation_stub.RecommendBooks(grpc_request, timeout=3.0))

        recommendations = []

        for item in stream:
            recommendations.append({
                "book_id": item.book_id,
                "title": item.title,
                "author_names": list(item.author_names),
                "publication_year": item.publication_year or None,
                "score": item.score,
                "reason": item.reason,
            })

    except grpc.RpcError as exc:
        logger.exception("Ошибка вызова gRPC-сервиса")

        errors = {
            grpc.StatusCode.INVALID_ARGUMENT: (400,"Некорректные параметры рекомендаций"),
            grpc.StatusCode.NOT_FOUND: (404, "Пользователь не найден"),
            grpc.StatusCode.UNAVAILABLE: (503, "Сервис рекомендаций временно недоступен"),
            grpc.StatusCode.DEADLINE_EXCEEDED: (504, "Истекло время ожидания gRPC-сервиса"),
        }

        status_code, detail = errors.get(exc.code(), (502, "Ошибка при обращении к сервису рекомендаций"))

        raise HTTPException(status_code=status_code, detail=detail) from exc

    return {
        "recommendations": recommendations,
    }
