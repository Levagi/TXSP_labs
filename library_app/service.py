from datetime import date, datetime, timezone, timedelta

from argon2 import PasswordHasher
from sqlalchemy import select, exists
from sqlalchemy.orm import Session
from sqlalchemy.orm import selectinload

from .models import User, Author, Book, Loan, book_authors

APP_TZ = timezone(timedelta(hours=4))
_hasher = PasswordHasher()


class LibraryError(ValueError):
    pass


class NotFoundError(LibraryError):
    pass


class ConflictError(LibraryError):
    pass


def clean(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise LibraryError(f'Требуется непустая строка длиной до {limit} символов')
    return value.strip()


def email_value(value):
    value = clean(value, 254).lower()
    if value.count('@') != 1 or any(c.isspace() for c in value) or not all(value.split('@')):
        raise LibraryError('Некорректная электронная почта')
    return value


def hash_password(value):
    if not isinstance(value, str) or len(value) < 8:
        raise LibraryError('Пароль должен содержать минимум 8 символов')
    return _hasher.hash(value)


class LibraryService:
    def __init__(self, session: Session):
        self.s = session

    def _get(self, model, obj_id, lock=False):
        stmt = select(model).where(model.id == obj_id)
        if lock:
            stmt = stmt.with_for_update()
        obj = self.s.scalar(stmt)
        if obj is None:
            raise LibraryError(f'{model.__name__} с id={obj_id} не найден')
        return obj

    def _librarian(self, actor_id):
        if self._get(User, actor_id).role != 'librarian':
            raise PermissionError('Операция доступна только библиотекарю')

    def create_user(self, full_name, email, password):
        user = User(full_name=clean(full_name, 150), email=email_value(email),
                    password_hash=hash_password(password), role='reader')
        self.s.add(user)
        self.s.flush()
        return user

    def get_user(self, actor_id, user_id):
        if actor_id != user_id:
            self._librarian(actor_id)
        return self._get(User, user_id)

    def list_users(self, actor_id, email=None):
        self._librarian(actor_id)
        stmt = select(User).order_by(User.id)
        if email is not None:
            stmt = stmt.where(User.email == email_value(email))
        return list(self.s.scalars(stmt))

    def update_user(self, actor_id, user_id, *, full_name=None, email=None, password=None):
        self.get_user(actor_id, user_id)
        user = self._get(User, user_id, lock=True)
        if full_name is not None:
            user.full_name = clean(full_name, 150)
        if email is not None:
            user.email = email_value(email)
        if password is not None:
            user.password_hash = hash_password(password)
        self.s.flush()
        return user

    def delete_user(self, actor_id, user_id):
        self._librarian(actor_id)
        user = self._get(User, user_id, lock=True)
        if user.role == 'librarian':
            raise LibraryError('Удаление библиотекарей не предусмотрено')
        if self.s.scalar(select(exists().where(Loan.reader_id == user_id))):
            raise LibraryError('Нельзя удалить читателя с историей выдач')
        self.s.delete(user)
        self.s.flush()

    def create_author(self, actor_id, full_name):
        self._librarian(actor_id)
        author = Author(full_name=clean(full_name, 150))
        self.s.add(author)
        self.s.flush()
        return author

    def get_author(self, author_id):
        return self._get(Author, author_id)

    def list_authors(self):
        return list(self.s.scalars(select(Author).order_by(Author.full_name, Author.id)))

    def update_author(self, actor_id, author_id, full_name):
        self._librarian(actor_id)
        author = self._get(Author, author_id, lock=True)
        author.full_name = clean(full_name, 150)
        self.s.flush()
        return author

    def delete_author(self, actor_id, author_id):
        self._librarian(actor_id)
        author = self._get(Author, author_id, lock=True)
        if self.s.scalar(select(exists().where(book_authors.c.author_id == author_id))):
            raise LibraryError('Автор связан с книгами')
        self.s.delete(author)
        self.s.flush()

    def _authors(self, author_ids):
        ids = sorted(set(author_ids))
        if not ids:
            raise LibraryError('Укажите хотя бы одного автора')
        return [self._get(Author, obj_id) for obj_id in ids]

    @staticmethod
    def _year(year):
        if year is not None and (type(year) is not int or not 1 <= year <= 32767):
            raise LibraryError('Год должен быть положительным SMALLINT или None')
        return year

    def create_book(self, actor_id, inventory_number, title, author_ids, publication_year=None):
        self._librarian(actor_id)
        book = Book(inventory_number=clean(inventory_number, 50), title=clean(title, 300),
                    publication_year=self._year(publication_year), authors=self._authors(author_ids))
        self.s.add(book)
        self.s.flush()
        return book

    def get_book(self, book_id):
        return self._get(Book, book_id)

    def list_books(self, title=None, author=None, available_only=False):
        stmt = select(Book).order_by(Book.id)
        if title:
            stmt = stmt.where(Book.title.icontains(title, autoescape=True))
        if author:
            stmt = stmt.where(Book.authors.any(Author.full_name.icontains(author, autoescape=True)))
        if available_only:
            stmt = stmt.where(~Book.loans.any(Loan.returned_at.is_(None)))
        return list(self.s.scalars(stmt))

    def is_available(self, book_id):
        self.get_book(book_id)
        return not self.s.scalar(select(exists().where(Loan.book_id == book_id, Loan.returned_at.is_(None))))

    def update_book(self, actor_id, book_id, **changes):
        self._librarian(actor_id)
        if set(changes) - {'inventory_number', 'title', 'publication_year', 'author_ids'}:
            raise LibraryError('Неизвестные поля книги')
        book = self._get(Book, book_id, lock=True)
        for field, limit in [('inventory_number', 50), ('title', 300)]:
            if field in changes:
                setattr(book, field, clean(changes[field], limit))
        if 'publication_year' in changes:
            book.publication_year = self._year(changes['publication_year'])
        if 'author_ids' in changes:
            book.authors = self._authors(changes['author_ids'])
        self.s.flush()
        return book

    def delete_book(self, actor_id, book_id):
        self._librarian(actor_id)
        book = self._get(Book, book_id, lock=True)
        if self.s.scalar(select(exists().where(Loan.book_id == book_id))):
            raise LibraryError('Нельзя удалить книгу с историей выдач')
        self.s.delete(book)
        self.s.flush()

    def issue_book(self, actor_id, reader_id, book_id, due_date):
        self._librarian(actor_id)
        reader = self._get(User, reader_id, lock=True)
        if reader.role != 'reader':
            raise LibraryError('Получатель должен быть читателем')
        self._get(Book, book_id, lock=True)
        now = datetime.now(timezone.utc)
        if type(due_date) is not date or due_date < now.astimezone(APP_TZ).date():
            raise LibraryError('Дата возврата не может быть раньше даты выдачи')
        if not self.is_available(book_id):
            raise LibraryError('Экземпляр уже выдан')
        loan = Loan(reader_id=reader_id, book_id=book_id, issued_at=now, due_date=due_date)
        self.s.add(loan)
        self.s.flush()
        return loan

    def get_loan(self, actor_id, loan_id):
        loan = self._get(Loan, loan_id)
        self.get_user(actor_id, loan.reader_id)
        return loan

    def list_loans(self, actor_id, reader_id=None, active_only=False):
        if reader_id is None:
            self._librarian(actor_id)
        else:
            self.get_user(actor_id, reader_id)
        stmt = select(Loan).order_by(Loan.issued_at.desc(), Loan.id.desc())
        if reader_id is not None:
            stmt = stmt.where(Loan.reader_id == reader_id)
        if active_only:
            stmt = stmt.where(Loan.returned_at.is_(None))
        return list(self.s.scalars(stmt))

    def return_book(self, actor_id, loan_id):
        self._librarian(actor_id)
        loan = self._get(Loan, loan_id, lock=True)
        if loan.returned_at is not None:
            raise LibraryError('Книга уже возвращена')
        loan.returned_at = datetime.now(timezone.utc)
        self.s.flush()
        return loan
    
    def get_recommendation_data(self, actor_id):
        self._get(User, actor_id)

        history = list(self.s.scalars(
            select(Loan)
            .where(Loan.reader_id == actor_id)
            .options(selectinload(Loan.book).selectinload(Book.authors))
            .order_by(Loan.issued_at.desc(), Loan.id.desc())
        ))

        available_books = list(self.s.scalars(
            select(Book).where(~Book.loans.any(Loan.returned_at.is_(None)))
            .options(selectinload(Book.authors))
            .order_by(Book.id)
        ))

        return history, available_books
