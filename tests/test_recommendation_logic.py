import pytest
from library_app.recommendation_logic import make_recommendations
from library_app.proto import recommendations_pb2 as pb2

def test_ranks_books_by_author_frequency_and_excludes_borrowed():
    request = pb2.RecommendBooksRequest(reader_id=7, limit=5)
    request.borrowed_book_ids.append(1)
    request.preferred_author_names.extend(["Александр Пушкин", "Александр Пушкин", "Лев Толстой"])
    request.candidates.add(book_id=1, title="Уже выдана", author_names=["Александр Пушкин"])
    request.candidates.add(book_id=2, title="Пушкин", author_names=["Александр Пушкин"])
    request.candidates.add(book_id=3, title="Толстой", author_names=["Лев Толстой"])
    request.candidates.add(book_id=4, title="Другой", author_names=["Другой автор"])
    result = make_recommendations(request)
    assert [x.book_id for x in result.recommendations] == [2, 3]
    assert result.recommendations[0].score == pytest.approx(2 / 3, abs=0.001)

def test_empty_history_returns_explanation():
    result = make_recommendations(pb2.RecommendBooksRequest(reader_id=1, limit=5))
    assert not result.recommendations
    assert "истории" in result.message.lower()

def test_invalid_reader_id_is_rejected():
    with pytest.raises(ValueError):
        make_recommendations(pb2.RecommendBooksRequest(reader_id=0, limit=5))

def test_invalid_limit_is_rejected():
    with pytest.raises(ValueError):
        make_recommendations(pb2.RecommendBooksRequest(reader_id=1, limit=51))
