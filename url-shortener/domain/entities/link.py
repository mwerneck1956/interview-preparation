from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator
from urllib.parse import urlparse
from uuid import UUID, uuid4

class Link(BaseModel):
    original_url : str
    short_code: str
    id: UUID = Field(default_factory=uuid4)

    @field_validator("original_url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        parsed = urlparse(value)

        if parsed.scheme not in ("http" , "https"):
            raise ValueError("Invalid URL scheme")

        if  not parsed.hostname:
            raise ValueError("Invalid URL")

        return value
