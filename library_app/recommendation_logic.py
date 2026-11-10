"""Алгоритм рекомендаций. Не зависит от FastAPI и SQLAlchemy."""
from collections import Counter
from .proto import recommendations_pb2 as pb2

DEFAULT_LIMIT = 5
MAX_LIMIT = 50

def _normalize(name: str) -> str:
    return " ".join(name.casefold().split())

def make_recommendations(request: pb2.RecommendBooksRequest) -> pb2.RecommendBooksResponse:
    if request.reader_id <= 0:
        raise ValueError("reader_id должен быть положительным")
    limit = request.limit or DEFAULT_LIMIT
    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f"limit должен находиться в диапазоне от 1 до {MAX_LIMIT}")

    weights: Counter[str] = Counter()
    display_names: dict[str, str] = {}
    for name in request.preferred_author_names:
        key = _normalize(name)
        if key:
            weights[key] += 1
            display_names.setdefault(key, " ".join(name.split()))

    response = pb2.RecommendBooksResponse(reader_id=request.reader_id)
    if not weights:
        response.message = "В истории читателя пока нет выданных книг. Для рекомендаций нужна история чтения."
        return response

    borrowed = set(request.borrowed_book_ids)
    total_weight = sum(weights.values())
    ranked = []
    seen = set()
    for book in request.candidates:
        if book.book_id <= 0 or book.book_id in borrowed or book.book_id in seen:
            continue
        seen.add(book.book_id)
        matched = {_normalize(n) for n in book.author_names if _normalize(n) in weights}
        if not matched:
            continue
        score = sum(weights[n] for n in matched) / total_weight
        names = sorted((display_names[n] for n in matched), key=str.casefold)
        ranked.append((score, len(matched), book.title.casefold(), book.book_id, book, names))

    ranked.sort(key=lambda x: (-x[0], -x[1], x[2], x[3]))
    for score, _, _, _, book, names in ranked[:limit]:
        response.recommendations.add(
            book_id=book.book_id, title=book.title, author_names=book.author_names,
            publication_year=book.publication_year, score=round(score, 4),
            reason="Совпадение по авторам: " + ", ".join(names),
        )
    response.message = ("Рекомендации сформированы по истории выдач читателя." if response.recommendations
                        else "В доступном каталоге нет непрочитанных книг с авторами из истории выдач читателя.")
    return response
