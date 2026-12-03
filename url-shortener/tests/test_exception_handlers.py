import unittest
from functools import partial
from unittest.mock import Mock

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import ResponseValidationError
from fastapi.testclient import TestClient
from httpx import Response

from application.use_cases.create_link import CreateLinkUseCase
from domain.exceptions import DatabaseUnavailableError, LinkRepositoryError
from infrastructure.id_generators.snowflake import ClockMovedBackwardsError
from main import app
from presentation.dependencies import get_create_link_use_case
from presentation.exception_handlers import register_exception_handlers

LOGGER = "presentation.exception_handlers"


class ExceptionHandlerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.use_case = Mock(spec=CreateLinkUseCase)
        previous_overrides = app.dependency_overrides.copy()

        def restore_overrides() -> None:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(previous_overrides)

        self.addCleanup(restore_overrides)
        app.dependency_overrides[get_create_link_use_case] = lambda: self.use_case
        # Starlette re-raises unexpected errors after sending their response.
        self.client = self.enterContext(TestClient(app, raise_server_exceptions=False))

    def post_failure(self, error: Exception) -> Response:
        self.use_case.execute.side_effect = error
        with self.assertLogs(LOGGER, level="ERROR") as logs:
            response = self.client.post(
                "/short", json={"original_url": "https://example.com"}
            )
        self.assertIs(logs.records[0].exc_info[1], error)
        self.assertIsNotNone(logs.records[0].exc_info[2])
        self.assertNotIn(str(error), response.text)
        self.use_case.execute.assert_awaited_once()
        return response

    def test_repository_failure_returns_safe_500_and_logs_traceback(self) -> None:
        error = LinkRepositoryError("private SQL statement and password")
        response = self.post_failure(error)
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["detail"]["code"], "STORAGE_ERROR")
        self.assertEqual(set(response.json()["detail"]), {"code", "message"})

    def test_database_unavailable_returns_503(self) -> None:
        response = self.post_failure(DatabaseUnavailableError("private connection URL"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "DATABASE_UNAVAILABLE")

    def test_clock_rollback_returns_503(self) -> None:
        response = self.post_failure(ClockMovedBackwardsError("private clock details"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "ID_GENERATION_UNAVAILABLE")

    def test_unexpected_error_returns_generic_500(self) -> None:
        response = self.post_failure(RuntimeError("private unexpected failure"))
        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json(),
            {
                "detail": {
                    "code": "INTERNAL_ERROR",
                    "message": "Ocorreu um erro interno.",
                }
            },
        )

    def test_dependency_failures_are_handled_before_route_execution(self) -> None:
        cases = (
            (
                DatabaseUnavailableError("private connection failure"),
                503,
                "DATABASE_UNAVAILABLE",
            ),
            (ValueError("private invalid configuration"), 500, "INTERNAL_ERROR"),
        )
        for error, status, code in cases:
            with self.subTest(error=type(error).__name__):

                def failing_dependency(error):
                    raise error

                app.dependency_overrides[get_create_link_use_case] = partial(
                    failing_dependency, error
                )
                with self.assertLogs(LOGGER, level="ERROR") as logs:
                    response = self.client.post(
                        "/short", json={"original_url": "https://example.com"}
                    )
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["detail"]["code"], code)
                self.assertNotIn(str(error), response.text)
                self.assertIs(logs.records[0].exc_info[1], error)
                self.use_case.execute.assert_not_called()

    def test_validation_errors_include_locations_without_echoing_input(self) -> None:
        cases = (
            {},
            {"original_url": "ftp://private-input.example/path"},
            {"original_url": {"password": "private-input"}},
        )
        for body in cases:
            with self.subTest(body=body):
                response = self.client.post("/short", json=body)
                self.assertEqual(response.status_code, 422)
                detail = response.json()["detail"]
                self.assertEqual(detail["code"], "VALIDATION_ERROR")
                self.assertTrue(detail["details"])
                for issue in detail["details"]:
                    self.assertEqual(set(issue), {"location", "code", "message"})
                    self.assertEqual(issue["location"][:2], ["body", "original_url"])
                self.assertNotIn("private-input", response.text)
                self.use_case.execute.assert_not_called()

    def test_malformed_json_uses_validation_envelope(self) -> None:
        response = self.client.post(
            "/short",
            content='{"original_url":',
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "VALIDATION_ERROR")
        self.use_case.execute.assert_not_called()

    def test_response_validation_failure_is_internal_error(self) -> None:
        self.use_case.execute.return_value = {"private": "invalid response"}
        with self.assertLogs(LOGGER, level="ERROR") as logs:
            response = self.client.post(
                "/short", json={"original_url": "https://example.com"}
            )
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["detail"]["code"], "INTERNAL_ERROR")
        self.assertNotIn("private", response.text)
        self.assertIsInstance(logs.records[0].exc_info[1], ResponseValidationError)

    def test_not_found_preserves_404(self) -> None:
        response = self.client.get("/missing-route")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"]["code"], "HTTP_404")

    def test_method_not_allowed_preserves_allow_header(self) -> None:
        response = self.client.get("/short")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.json()["detail"]["code"], "HTTP_405")
        self.assertIn("POST", response.headers["allow"])

    def test_openapi_documents_standard_errors_and_success(self) -> None:
        schema = self.client.get("/openapi.json").json()
        responses = schema["paths"]["/short"]["post"]["responses"]
        for status in ("422", "500", "503"):
            with self.subTest(status=status):
                ref = responses[status]["content"]["application/json"]["schema"]["$ref"]
                self.assertEqual(ref, "#/components/schemas/ErrorResponse")
        self.assertIn("201", responses)


class HttpExceptionHandlerTests(unittest.TestCase):
    def client_for_error(self, error: HTTPException) -> TestClient:
        test_app = FastAPI()
        register_exception_handlers(test_app)

        @test_app.get("/failure")
        def failure() -> None:
            raise error

        return self.enterContext(TestClient(test_app))

    def test_http_exception_status_messages_and_headers_are_preserved(self) -> None:
        cases = (
            (401, {"WWW-Authenticate": "Bearer"}),
            (429, {"Retry-After": "60"}),
        )
        for status, headers in cases:
            with self.subTest(status=status):
                client = self.client_for_error(
                    HTTPException(
                        status_code=status, detail="Public explanation", headers=headers
                    )
                )
                response = client.get("/failure")
                self.assertEqual(response.status_code, status)
                self.assertEqual(
                    response.json()["detail"],
                    {"code": f"HTTP_{status}", "message": "Public explanation"},
                )
                for name, value in headers.items():
                    self.assertEqual(response.headers[name], value)

    def test_explicit_public_code_is_preserved_without_arbitrary_data(self) -> None:
        client = self.client_for_error(
            HTTPException(
                status_code=400,
                detail={
                    "code": "INVALID_OPERATION",
                    "message": "Public message",
                    "private": "should be discarded",
                },
            )
        )
        response = client.get("/failure")
        self.assertEqual(
            response.json(),
            {"detail": {"code": "INVALID_OPERATION", "message": "Public message"}},
        )

    def test_http_server_error_does_not_expose_detail(self) -> None:
        client = self.client_for_error(
            HTTPException(status_code=500, detail="private SQL and password")
        )
        with self.assertLogs(LOGGER, level="ERROR"):
            response = client.get("/failure")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["detail"]["code"], "HTTP_500")
        self.assertNotIn("private", response.text)


if __name__ == "__main__":
    unittest.main()
