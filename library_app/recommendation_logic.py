"""Алгоритм рекомендаций. Не зависит от FastAPI и SQLAlchemy."""
from collections import Counter
from .proto import recommendations_pb2 as pb2

DEFAULT_LIMIT = 5
MAX_LIMIT = 50

def _normalize(name: str) -> str:
    return " ".join(name.casefold().split())

def make_recommendations(history, available_books, limit=DEFAULT_LIMIT) -> list[pb2.BookRecommendation]:
    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f"limit должен находиться в диапазоне от 1 до {MAX_LIMIT}")
    
    weights = Counter()
    display_names = {}
    borrowed = set()

    for loan in history:
        borrowed.add(loan.book_id)

        for author in loan.book.authors:
            key = _normalize(author.full_name)

            if key:
                weights[key] += 1
                display_names.setdefault(key, " ".join(author.full_name.split()))

    if not weights:
        return []

    total_weight = sum(weights.values())
    ranked = []
    seen = set()

    for book in available_books:
        if book.id in borrowed or book.id in seen:
            continue

        seen.add(book.id)

        matched = {_normalize(author.full_name) for author in book.authors if _normalize(author.full_name) in weights}

        if not matched:
            continue

        score = sum(weights[name] for name in matched) / total_weight

        names = sorted((display_names[name] for name in matched), key=str.casefold)

        ranked.append((score, len(matched), book.title.casefold(), book.id, book, names))

    ranked.sort(key=lambda item: (-item[0], -item[1], item[2], item[3]))

    recommendations = []

    for score, _, _, _, book, names in ranked[:limit]:
        recommendations.append(
            pb2.BookRecommendation(
                book_id=book.id,
                title=book.title,
                author_names=[author.full_name for author in book.authors],
                publication_year=book.publication_year or 0,
                score=round(score, 4),
                reason="Совпадение по авторам: " + ", ".join(names),
            )
        )

    return recommendations
