from getpass import getpass
from .db import make_engine, make_session_factory
from .models import User
from .service import clean, email_value, hash_password


def main():
    name = clean(input('Имя библиотекаря: '), 150)
    email = email_value(input('Электронная почта: '))
    password = getpass('Пароль (минимум 8 символов): ')
    if password != getpass('Повтор пароля: '):
        raise ValueError('Пароли не совпадают')
    password_hash = hash_password(password)
    engine = make_engine()
    try:
        with make_session_factory(engine).begin() as session:
            user = User(full_name=name, email=email, password_hash=password_hash, role='librarian')
            session.add(user)
            session.flush()
            user_id = user.id
        print(f'Библиотекарь создан: id={user_id}')
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
