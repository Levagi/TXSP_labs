"""HTML для API Service. Все операции проходят через существующий REST API."""
from pathlib import Path

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(prefix="/ui", include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).with_name("templates"))
COOKIE = "library_token"


def redirect(path=""):
    return RedirectResponse("/ui/" + path, status_code=303)


def render(request, page, status=200, **data):
    return templates.TemplateResponse(
        request=request, name="library.html", context={"page": page, **data},
        status_code=status, headers={"Cache-Control": "no-store"},
    )


class APIError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


async def api(request, path, method="GET", **kwargs):
    # ASGITransport передаёт HTTP-запрос тому же FastAPI без сетевого соединения.
    token = request.cookies.get(COOKIE)
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    transport = httpx.ASGITransport(app=request.app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://library") as client:
        response = await client.request(method, path, headers=headers, **kwargs)
    if response.is_error:
        try:
            detail = response.json()["detail"]
            if isinstance(detail, list):
                detail = " · ".join(f"{e['loc'][-1]} — {e['msg']}" for e in detail)
        except (ValueError, KeyError, TypeError, IndexError):
            detail = "Ошибка сервера. Проверьте логи API."
        raise APIError(response.status_code, detail)
    if response.content:
        return response.json()


async def handle_api_error(request: Request, exc: APIError):
    if exc.status == 401 and request.url.path != "/ui/login":
        response = redirect("login")
        response.delete_cookie(COOKIE, path="/ui")
        return response
    return render(request, "error", exc.status, error=exc.message)


@router.get("/login")
@router.get("/register")
async def account(request: Request):
    return render(request, request.url.path.split("/")[-1])


@router.get("/")
async def home(request: Request, title: str = "", author: str = "", available: bool = False):
    user = await api(request, "/users/me")
    params = {"available_only": available}
    if title.strip():
        params["title"] = title.strip()
    if author.strip():
        params["author"] = author.strip()
    return render(request, "books", user=user, books=await api(request, "/books", params=params),
                  title=title, author=author, available=available)


@router.get("/books/new")
@router.get("/books/{book_id}/edit")
async def book_form(request: Request, book_id: int | None = None):
    user = await api(request, "/users/me")
    book = await api(request, f"/books/{book_id}") if book_id is not None else None
    return render(request, "form", user=user, book=book, authors=await api(request, "/authors"))


@router.get("/books/{book_id}")
async def card(request: Request, book_id: int):
    user = await api(request, "/users/me")
    book = await api(request, f"/books/{book_id}")
    state = await api(request, f"/books/{book_id}/availability")
    readers = []
    if user["role"] == "librarian" and state["available"]:
        readers = [u for u in await api(request, "/users") if u["role"] == "reader"]
    return render(request, "card", user=user, book=book, available=state["available"], readers=readers)


@router.get("/authors")
async def authors(request: Request):
    return render(request, "authors", user=await api(request, "/users/me"),
                  authors=await api(request, "/authors"))


@router.get("/loans")
async def loans(request: Request, active: bool = False):
    user = await api(request, "/users/me")
    params = {"active_only": active}
    if user["role"] == "reader":
        params["reader_id"] = user["id"]
    rows = await api(request, "/loans", params=params)
    books = {b["id"]: b["title"] for b in await api(request, "/books")}
    users = await api(request, "/users") if user["role"] == "librarian" else [user]
    return render(request, "loans", user=user, rows=rows, books=books, active=active,
                  names={u["id"]: u["full_name"] for u in users})


@router.get("/recommendations")
async def recommendations(request: Request):
    user = await api(request, "/users/me")
    result = await api(request, "/recommendations")
    return render(request, "recommendations", user=user, items=result["recommendations"])


def number(value):
    try:
        return int(value)
    except (ValueError, TypeError):
        raise APIError(422, "Проверьте числовые поля формы.") from None


async def fields(request):
    if request.headers.get("origin") != str(request.base_url).rstrip("/"):
        raise APIError(403, "Откройте форму на сайте библиотеки.")
    return await request.form()


@router.post("/register")
async def register(request: Request):
    form = await fields(request)
    await api(request, "/register", "POST", json=dict(form))
    return redirect("login?registered=1")


@router.post("/login")
async def login(request: Request):
    form = await fields(request)
    result = await api(request, "/login", "POST", json=dict(form))
    response = redirect()
    response.set_cookie(COOKIE, result["access_token"], max_age=result["expires_in"],
                        httponly=True, secure=request.url.scheme == "https",
                        samesite="lax", path="/ui")
    return response


@router.post("/logout")
async def logout(request: Request):
    await fields(request)
    response = redirect("login")
    response.delete_cookie(COOKIE, path="/ui")
    return response


@router.post("/books")
@router.post("/books/{book_id}/edit")
async def save_book(request: Request, book_id: int | None = None):
    form = await fields(request)
    year = form.get("publication_year")
    payload = dict(title=form.get("title"), inventory_number=form.get("inventory_number"),
                   publication_year=number(year) if year else None,
                   author_ids=[number(i) for i in form.getlist("author_ids")])
    if book_id is None:
        book = await api(request, "/books", "POST", json=payload)
    else:
        book = await api(request, f"/books/{book_id}", "PATCH", json=payload)
    return redirect(f"books/{book['id']}")


@router.post("/books/{book_id}/delete")
async def delete_book(request: Request, book_id: int):
    await fields(request)
    await api(request, f"/books/{book_id}", "DELETE")
    return redirect()


@router.post("/authors")
@router.post("/authors/{author_id}/edit")
async def save_author(request: Request, author_id: int | None = None):
    data = {"full_name": (await fields(request)).get("full_name")}
    if author_id is None:
        await api(request, "/authors", "POST", json=data)
    else:
        await api(request, f"/authors/{author_id}", "PATCH", json=data)
    return redirect("authors")


@router.post("/loans")
async def issue(request: Request):
    form = await fields(request)
    await api(request, "/loans", "POST", json={
        "book_id": number(form.get("book_id")), "reader_id": number(form.get("reader_id")),
        "due_date": form.get("due_date"),
    })
    return redirect("loans")


@router.post("/loans/{loan_id}/return")
async def return_book(request: Request, loan_id: int):
    await fields(request)
    await api(request, f"/loans/{loan_id}/return", "PATCH")
    return redirect("loans")
