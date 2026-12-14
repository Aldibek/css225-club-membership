from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class InputModel(BaseModel):
    """Base for request bodies: trims strings and rejects unknown fields."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Page[T](BaseModel):
    items: list[T]
    total: int
    page: int
    size: int
    pages: int


class Message(BaseModel):
    detail: str


Text500 = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
