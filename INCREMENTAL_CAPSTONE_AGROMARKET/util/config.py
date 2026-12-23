"""Environment configuration loader for SQL Server and MongoDB connections."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from exception.domain_exceptions import ValidationException

_DEFAULT_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def load_dotenv_file(env_path: Optional[Path] = None) -> None:
    """Load key=value pairs from a .env file into os.environ without overwriting existing keys."""
    target = env_path or _DEFAULT_ENV_PATH
    if not target.exists():
        return

    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and (
            (value.startswith('"') and value.endswith('"'))
            or (value.startswith("'") and value.endswith("'"))
        ):
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


@dataclass(frozen=True)
class DatabaseConfig:
    """Immutable configuration holding SQL Server and MongoDB connection settings."""

    sql_server: str
    sql_database: str
    sql_driver: str
    sql_trusted_connection: bool
    sql_username: str
    sql_password: str
    mongo_uri: str
    mongo_database: str

    @classmethod
    def from_env(
        cls,
        use_test_db: bool = False,
        env_path: Optional[Path] = None,
    ) -> "DatabaseConfig":
        """Build a DatabaseConfig from environment variables and optional .env file."""
        load_dotenv_file(env_path)

        sql_server = os.getenv("SQL_SERVER", "").strip()
        sql_driver = os.getenv("SQL_DRIVER", "ODBC Driver 17 for SQL Server").strip()
        trusted_raw = os.getenv("SQL_TRUSTED_CONNECTION", "no").strip().lower()
        sql_trusted = trusted_raw in {"yes", "true", "1"}
        sql_username = os.getenv("SQL_USERNAME", "").strip()
        sql_password = os.getenv("SQL_PASSWORD", "")

        sql_db_key = "SQL_TEST_DATABASE" if use_test_db else "SQL_DATABASE"
        default_sql_db = "AgroMarketDB_Test" if use_test_db else "AgroMarketDB"
        sql_database = os.getenv(sql_db_key, default_sql_db).strip()

        mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017").strip()
        mongo_db_key = "MONGO_TEST_DATABASE" if use_test_db else "MONGO_DATABASE"
        default_mongo_db = "AgroMarketAuditDB_Test" if use_test_db else "AgroMarketAuditDB"
        mongo_database = os.getenv(mongo_db_key, default_mongo_db).strip()

        if not sql_server:
            raise ValidationException(
                "SQL_SERVER is not configured. Set it in your .env file."
            )
        if not sql_trusted and (not sql_username or not sql_password):
            raise ValidationException(
                "SQL_USERNAME and SQL_PASSWORD are required when SQL_TRUSTED_CONNECTION is not enabled."
            )
        if not mongo_uri:
            raise ValidationException(
                "MONGO_URI is not configured. Set it in your .env file."
            )

        return cls(
            sql_server=sql_server,
            sql_database=sql_database,
            sql_driver=sql_driver,
            sql_trusted_connection=sql_trusted,
            sql_username=sql_username,
            sql_password=sql_password,
            mongo_uri=mongo_uri,
            mongo_database=mongo_database,
        )

    def build_odbc_connection_string(self) -> str:
        """Assemble a pyodbc connection string without logging or exposing credentials."""
        parts = [
            f"DRIVER={{{self.sql_driver}}}",
            f"SERVER={self.sql_server}",
            f"DATABASE={self.sql_database}",
        ]
        if self.sql_trusted_connection:
            parts.append("Trusted_Connection=yes")
        else:
            parts.append(f"UID={self.sql_username}")
            parts.append(f"PWD={self.sql_password}")

        if "18" in self.sql_driver:
            parts.append("Encrypt=yes")
            parts.append("TrustServerCertificate=yes")

        return ";".join(parts) + ";"
