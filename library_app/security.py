"""JWT-токен идентифицирует пользователя; роль всегда читается из БД."""
import os
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import HTTPException
from sqlalchemy import select
from .models import User

hasher = PasswordHasher()
# Сравнение с фиктивным хешем при неизвестной почте уменьшает разницу времени ответа.
dummy_hash = hasher.hash('dummy-password-never-used-for-login')


def jwt_secret():
    value = os.getenv('JWT_SECRET', '')
    if len(value.encode()) < 32:
        raise RuntimeError('Укажите случайный JWT_SECRET длиной минимум 32 байта в .env')
    return value


def unauthorized():
    return HTTPException(401, 'Неверные учётные данные или токен', headers={'WWW-Authenticate': 'Bearer'})


def authenticate(session, email, password):
    user = session.scalar(select(User).where(User.email == str(email).strip().lower()))
    try:
        hasher.verify(user.password_hash if user else dummy_hash, password)
    except (VerificationError, InvalidHashError):
        raise unauthorized()
    if user is None:
        raise unauthorized()
    return user


def create_token(user):
    now = datetime.now(timezone.utc)
    return jwt.encode({'sub': str(user.id), 'iat': now, 'exp': now + timedelta(hours=1)},
                      jwt_secret(), algorithm='HS256')


def decode_user_id(token):
    try:
        data = jwt.decode(token, jwt_secret(), algorithms=['HS256'],
                          options={'require': ['sub', 'iat', 'exp']})
        user_id = int(data['sub'])
        if user_id <= 0:
            raise ValueError('Invalid ID')
        return user_id
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized()
