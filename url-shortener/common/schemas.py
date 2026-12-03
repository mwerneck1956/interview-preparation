from pydantic import BaseModel


class ValidationIssue(BaseModel):
    location: list[str | int]
    code: str
    message: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[ValidationIssue] | None = None


class ErrorResponse(BaseModel):
    detail: ErrorDetail
