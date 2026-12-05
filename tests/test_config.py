"""Конфиг и утилиты."""

from app.config import Settings
from app.email_utils import send_email


class TestSettings:
    def test_defaults(self):
        s = Settings(
            _env_file=None,
            secret_key="x",
            database_url="sqlite:///./x.db",
        )
        assert s.algorithm == "HS256"
        assert isinstance(s.cors_origins_list, list)

    def test_postgres_url_normalize(self):
        s = Settings(
            _env_file=None,
            database_url="postgres://u:p@localhost/db",
            secret_key="x",
        )
        assert s.database_url.startswith("postgresql+psycopg://")

    def test_postgresql_already(self):
        s = Settings(
            _env_file=None,
            database_url="postgresql+psycopg://u:p@localhost/db",
            secret_key="x",
        )
        assert "+psycopg" in s.database_url


class TestEmail:
    def test_send_without_smtp_logs(self, capsys):
        send_email("a@b.c", "Subj", "Body text")
        out = capsys.readouterr().out
        assert "a@b.c" in out
        assert "Body text" in out
