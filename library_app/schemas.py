"""DTO: входные JSON и безопасные ответы. Не являются таблицами БД."""
from datetime import date, datetime
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Inventory = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Password = Annotated[str, Field(min_length=8, max_length=256)]
PositiveID = Annotated[int, Field(gt=0, strict=True)]
Year = Annotated[int, Field(ge=1, le=32767, strict=True)]
AuthorIDs = Annotated[list[PositiveID], Field(min_length=1)]


class InputDTO(BaseModel):
    model_config = ConfigDict(extra='forbid')


class OutputDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PatchDTO(InputDTO):
    @model_validator(mode='after')
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError('Передайте хотя бы одно поле')
        for field in self.model_fields_set:
            if getattr(self, field) is None and field != 'publication_year':
                raise ValueError(f'Поле {field} не может быть null')
        return self


class RegisterIn(InputDTO):
    full_name: Name
    email: EmailStr
    password: Password


class LoginIn(InputDTO):
    email: EmailStr
    password: Password


class UserPatch(PatchDTO):
    full_name: Name | None = None
    email: EmailStr | None = None
    password: Password | None = None


class UserOut(OutputDTO):
    id: int
    full_name: str
    email: str
    role: Literal['reader', 'librarian']


class TokenOut(BaseModel):
    access_token: str
    token_type: str = 'bearer'
    expires_in: int = 3600


class AuthorIn(InputDTO):
    full_name: Name


class AuthorOut(OutputDTO):
    id: int
    full_name: str


class BookIn(InputDTO):
    inventory_number: Inventory
    title: Title
    publication_year: Year | None = None
    author_ids: AuthorIDs


class BookPatch(PatchDTO):
    inventory_number: Inventory | None = None
    title: Title | None = None
    publication_year: Year | None = None
    author_ids: AuthorIDs | None = None


class BookOut(OutputDTO):
    id: int
    inventory_number: str
    title: str
    publication_year: int | None
    authors: list[AuthorOut]


class LoanIn(InputDTO):
    reader_id: PositiveID
    book_id: PositiveID
    due_date: date


class LoanOut(OutputDTO):
    id: int
    reader_id: int
    book_id: int
    issued_at: datetime
    due_date: date
    returned_at: datetime | None


class AvailabilityOut(BaseModel):
    book_id: int
    available: bool
