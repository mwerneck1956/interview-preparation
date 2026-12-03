import os
import unittest
from unittest.mock import patch

from infrastructure.database.config import get_database_url


class DatabaseConfigTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_defaults_match_local_postgres(self) -> None:
        url = get_database_url()
        self.assertEqual(url.drivername, "postgresql+psycopg")
        self.assertEqual(url.host, "localhost")
        self.assertEqual(url.port, 5433)
        self.assertEqual(url.database, "url_shortener")
        self.assertEqual(url.username, "url_shortener")

    @patch.dict(
        os.environ,
        {
            "POSTGRES_HOST": "database",
            "POSTGRES_PORT": "5433",
            "POSTGRES_DB": "links",
            "POSTGRES_USER": "tester",
            "POSTGRES_PASSWORD": "p@ss:/%word",
        },
        clear=True,
    )
    def test_individual_fields_preserve_special_password_characters(self) -> None:
        url = get_database_url()
        self.assertEqual(url.host, "database")
        self.assertEqual(url.port, 5433)
        self.assertEqual(url.database, "links")
        self.assertEqual(url.username, "tester")
        self.assertEqual(url.password, "p@ss:/%word")

    @patch.dict(
        os.environ,
        {
            "DATABASE_URL": "postgresql://tester:secret@remote:5434/links",
            "POSTGRES_HOST": "ignored",
        },
        clear=True,
    )
    def test_database_url_takes_precedence_and_selects_psycopg(self) -> None:
        url = get_database_url()
        self.assertEqual(url.drivername, "postgresql+psycopg")
        self.assertEqual(url.host, "remote")
        self.assertEqual(url.port, 5434)

    @patch.dict(os.environ, {"DATABASE_URL": "sqlite:///links.db"}, clear=True)
    def test_unsupported_database_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            get_database_url()


if __name__ == "__main__":
    unittest.main()
