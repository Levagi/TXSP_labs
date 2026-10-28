from datetime import date, datetime

from sqlalchemy import (BigInteger, CheckConstraint, Column, Date, DateTime,
                        ForeignKey, Identity, Index, SmallInteger, String,
                        Table, Text, func, text)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


book_authors = Table(
    'book_authors', Base.metadata,
    Column('book_id', BigInteger, ForeignKey('books.id', ondelete='CASCADE'), primary_key=True),
    Column('author_id', BigInteger, ForeignKey('authors.id', ondelete='RESTRICT'), primary_key=True),
)


class User(Base):
    __tablename__ = 'users'
    __table_args__ = (CheckConstraint("role IN ('reader', 'librarian')", name='ck_user_role'),)
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(20), server_default='reader')
    loans: Mapped[list['Loan']] = relationship(back_populates='reader', passive_deletes='all')


class Author(Base):
    __tablename__ = 'authors'
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150))
    books: Mapped[list['Book']] = relationship(secondary=book_authors, back_populates='authors', passive_deletes=True)


class Book(Base):
    __tablename__ = 'books'
    __table_args__ = (CheckConstraint('publication_year > 0', name='ck_book_year'),)
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    inventory_number: Mapped[str] = mapped_column(String(50), unique=True)
    title: Mapped[str] = mapped_column(String(300))
    publication_year: Mapped[int | None] = mapped_column(SmallInteger)
    authors: Mapped[list[Author]] = relationship(secondary=book_authors, back_populates='books', lazy='selectin')
    loans: Mapped[list['Loan']] = relationship(back_populates='book', passive_deletes='all')


class Loan(Base):
    __tablename__ = 'loans'
    __table_args__ = (
        CheckConstraint('returned_at IS NULL OR returned_at >= issued_at', name='ck_return_time'),
        Index('uq_active_book_loan', 'book_id', unique=True, postgresql_where=text('returned_at IS NULL')),
    )
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    reader_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='RESTRICT'), index=True)
    book_id: Mapped[int] = mapped_column(ForeignKey('books.id', ondelete='RESTRICT'), index=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    due_date: Mapped[date] = mapped_column(Date)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reader: Mapped[User] = relationship(back_populates='loans')
    book: Mapped[Book] = relationship(back_populates='loans')

# всех авторов, чьи книги брали в заданный период

