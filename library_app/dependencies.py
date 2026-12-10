from typing import Annotated
from fastapi import Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .models import User
from .service import LibraryService
from .security import decode_user_id, unauthorized

bearer = HTTPBearer(auto_error=False)


def get_session(request: Request):
    # Коммит/откат выполняются до отправки ответа благодаря scope='function'.
    with request.app.state.session_factory.begin() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session, scope='function')]


def get_service(session: SessionDep):
    return LibraryService(session)


ServiceDep = Annotated[LibraryService, Depends(get_service)]


def get_current_user(session: SessionDep,
                     credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        raise unauthorized()
    user_id = decode_user_id(credentials.credentials)
    user = session.get(User, user_id)
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
