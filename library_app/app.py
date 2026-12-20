from .web import router as web_router, APIError, handle_api_error
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from .db import make_engine, make_session_factory
from .security import jwt_secret
from .api import router
from .service import LibraryError, NotFoundError, ConflictError
from .grpc_client import create_recommendation_channel, create_recommendation_stub


@asynccontextmanager
async def lifespan(app):
    jwt_secret()  # Проверяем конфигурацию сразу при запуске.
    engine = make_engine()
    app.state.session_factory = make_session_factory(engine)
    # Канал создаётся один раз на время жизни API Service.
    grpc_channel = create_recommendation_channel()
    app.state.grpc_channel = grpc_channel
    app.state.recommendation_stub = create_recommendation_stub(grpc_channel)
    try:
        yield
    finally:
        grpc_channel.close()
        engine.dispose()


app = FastAPI(title='Библиотека — ЛР №2–6', version='6.0', lifespan=lifespan)
app.include_router(router)
app.include_router(web_router)

app.add_exception_handler(APIError, handle_api_error)


@app.exception_handler(NotFoundError)
async def not_found(request: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={'detail': str(exc)})


@app.exception_handler(ConflictError)
async def conflict(request: Request, exc: ConflictError):
    return JSONResponse(status_code=409, content={'detail': str(exc)})


@app.exception_handler(LibraryError)
async def business_error(request: Request, exc: LibraryError):
    return JSONResponse(status_code=400, content={'detail': str(exc)})


@app.exception_handler(PermissionError)
async def forbidden(request: Request, exc: PermissionError):
    return JSONResponse(status_code=403, content={'detail': str(exc)})


@app.exception_handler(IntegrityError)
async def integrity_error(request: Request, exc: IntegrityError):
    # Не отправляем клиенту SQL-запросы, пароли и внутренние детали драйвера.
    return JSONResponse(status_code=409, content={
        'detail': 'Конфликт данных: повтор уникального значения или нарушение связей/ограничений БД'
    })


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Стандартная ошибка может содержать входные данные, в том числе пароль.
    errors = [{'loc': list(e['loc']), 'msg': e['msg'], 'type': e['type']} for e in exc.errors()]
    return JSONResponse(status_code=422, content={'detail': errors})
