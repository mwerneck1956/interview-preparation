from urllib.parse import urlparse
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


def validate_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Invalid URL scheme")
    if not parsed.hostname:
        raise ValueError("Invalid URL")
    return value


class CreateLinkRequest(BaseModel):
    original_url: str

    @field_validator("original_url")
    @classmethod
    def validate_original_url(cls, value: str) -> str:
        return validate_url(value)


class Link(CreateLinkRequest):
    short_code: str
    id: UUID = Field(default_factory=uuid4)
