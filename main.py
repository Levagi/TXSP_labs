# from datetime import datetime, timedelta, timezone
# from library_app.db import make_engine, make_session_factory
# from library_app.service import LibraryService, APP_TZ, hash_password
# from sqlalchemy import select, exists
# from library_app.models import User, Author, Book, Loan, book_authors


# def main():
#     engine = make_engine()
#     SessionFactory = make_session_factory(engine)

#     try:
#         with SessionFactory.begin() as session:

#     finally:
#         engine.dispose()


# if __name__ == '__main__':
#     main()

            #     start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        #     end   = datetime(2024, 7, 1, tzinfo=timezone.utc)
        #     stmt = (
        #     select(Author).join(Book.authors).join(Loan, Loan.book_id == Book.id)
        #     .where(Loan.issued_at >= start, Loan.issued_at < end).distinct().order_by(Author.full_name)
        # )

        # authors = list(session.execute(stmt).scalars())
        # for author in authors:
        #     print(author.id, author.full_name)
        # print('\nГотово! Данные сохранены в PostgreSQL.')
            #        service = LibraryService(session)
            # librarian_id = 1
            # # 1. Создаём читателя, автора и экземпляр книги.
            # reader = service.create_user(
            #     'Иван Иванов', 'reader@example.com', 'Demo-password-123'
            # )
            # author = service.create_author(librarian_id, 'Александр Пушкин')
            # book = service.create_book(
            #     librarian_id, 'BOOK-001', 'Капитанская дочка',
            #     [author.id], publication_year=2020,
            # )
            # print('Создан читатель:', reader.id, reader.full_name)
            # print('Создана книга:', book.id, book.title)

            # # 2. Изменяем имя читателя и год издания книги.
            # service.update_user(reader.id, reader.id, full_name='Иван Петров')
            # service.update_book(librarian_id, book.id, publication_year=2024)
            # print('Новое имя:', reader.full_name)
            # print('Новый год издания:', book.publication_year)

            # # 3. Ищем книги по названию и выводим результат.
            # print('\nНайденные книги:')
            # for found in service.list_books(title='Капитанская'):
            #     print(found.id, found.title, found.publication_year)

            # # 4. Выдаём книгу читателю на две недели.
            # due_date = datetime.now(APP_TZ).date() + timedelta(days=14)
            # loan = service.issue_book(
            #     librarian_id, reader.id, book.id, due_date
            # )
            # print('\nВыдача оформлена:', loan.id)
            # print('Книга доступна:', service.is_available(book.id))

            # # 5. Смотрим текущие выдачи читателя.
            # for current in service.list_loans(reader.id, reader.id, active_only=True):
            #     print('На руках:', current.book.title, 'вернуть до', current.due_date)

            # # 6. Возвращаем книгу. Запись о выдаче остаётся в истории.
            # service.return_book(librarian_id, loan.id)
            # print('Книга возвращена. Доступна:', service.is_available(book.id))

            # # 7. Создаём и удаляем отдельную книгу без истории выдач.
            # temporary_author = service.create_author(librarian_id, 'Временный автор')
            # temporary_book = service.create_book(
            #     librarian_id, 'TEMP-001', 'Временная книга',
            #     [temporary_author.id],
            # )
            # print('\nДобавлена временная книга:', temporary_book.id)
            # service.delete_book(librarian_id, temporary_book.id)
            # service.delete_author(librarian_id, temporary_author.id)
            # print('Временная книга и её автор удалены') 