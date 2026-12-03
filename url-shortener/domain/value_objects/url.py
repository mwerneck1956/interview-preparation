from urllib.parse import urlparse

from pydantic import ConfigDict, RootModel, field_validator


class URL(RootModel[str]):
    model_config = ConfigDict(frozen=True)

    @field_validator("root")
    @classmethod
    def validate_url(cls, value: str) -> str:
        parsed = urlparse(value)

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Invalid URL scheme")

        if not parsed.hostname:
            raise ValueError("Invalid URL")

        return value

    def __str__(self) -> str:
        return self.root
