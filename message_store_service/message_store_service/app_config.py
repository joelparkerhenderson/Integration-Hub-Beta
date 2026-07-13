import os
from dataclasses import dataclass

_DEFAULT_SQL_ENCRYPT = "Yes"
_DEFAULT_SQL_TRUST_SERVER_CERTIFICATE = "No"


@dataclass
class AppConfig:
    connection_string: str | None
    service_bus_namespace: str | None
    ingress_queue_name: str
    microservice_id: str
    health_check_hostname: str | None
    health_check_port: int | None
    # SQL database configuration
    sql_server: str
    sql_database: str
    sql_username: str | None
    sql_password: str | None
    sql_encrypt: str = _DEFAULT_SQL_ENCRYPT
    sql_trust_server_certificate: str = _DEFAULT_SQL_TRUST_SERVER_CERTIFICATE
    # Optional client ID for user-assigned Managed Identity auth.
    # Leave unset (None) to use the system-assigned identity.
    managed_identity_client_id: str | None = None

    @staticmethod
    def read_env_config() -> "AppConfig":
        config = AppConfig(
            connection_string=_read_env("SERVICE_BUS_CONNECTION_STRING"),
            service_bus_namespace=_read_env("SERVICE_BUS_NAMESPACE"),
            ingress_queue_name=_read_required_env("INGRESS_QUEUE_NAME"),
            microservice_id=_read_required_env("MICROSERVICE_ID"),
            health_check_hostname=_read_env("HEALTH_CHECK_HOST"),
            health_check_port=_read_int_env("HEALTH_CHECK_PORT"),
            sql_server=_read_required_env("SQL_SERVER"),
            sql_database=_read_required_env("SQL_DATABASE"),
            sql_username=_read_env("SQL_USERNAME"),
            sql_password=_read_env("MSSQL_SA_PASSWORD"),
            sql_encrypt=_read_env("SQL_ENCRYPT") or _DEFAULT_SQL_ENCRYPT,
            sql_trust_server_certificate=(
                _read_env("SQL_TRUST_SERVER_CERTIFICATE") or _DEFAULT_SQL_TRUST_SERVER_CERTIFICATE
            ),
            managed_identity_client_id=_read_env("MANAGED_IDENTITY_CLIENT_ID"),
        )
        _validate_sql_security(config.sql_encrypt, config.sql_trust_server_certificate)
        return config


def _is_truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in ("1", "true", "yes", "on")


def _validate_sql_security(encrypt: str, trust_server_certificate: str) -> None:
    """Refuse to run with an unencrypted / cert-trusting SQL connection.

    The secure defaults (Encrypt=Yes, TrustServerCertificate=No) can be
    overridden via env vars, which is needed for the local dev stack (a
    certless SQL container). To stop those insecure settings silently reaching
    a higher environment, they are only permitted when ALLOW_INSECURE_SQL is
    explicitly set — otherwise startup fails fast.
    """
    encrypt_disabled = encrypt.strip().lower() in ("no", "false", "0", "optional")
    trust_enabled = trust_server_certificate.strip().lower() in ("yes", "true", "1")
    if (encrypt_disabled or trust_enabled) and not _is_truthy(os.getenv("ALLOW_INSECURE_SQL")):
        raise RuntimeError(
            "Insecure SQL transport settings detected "
            f"(SQL_ENCRYPT={encrypt!r}, SQL_TRUST_SERVER_CERTIFICATE={trust_server_certificate!r}). "
            "Refusing to start: patient data would be sent unencrypted or without server-"
            "certificate validation. Use Encrypt=Yes and TrustServerCertificate=No, or set "
            "ALLOW_INSECURE_SQL=true to explicitly opt in for local development only."
        )


def _read_env(name: str) -> str | None:
    return os.getenv(name)

def _read_required_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        raise RuntimeError(f"Missing required configuration: {name}")
    else:
        return value

def _read_int_env(name: str) -> int | None:
    value = os.getenv(name)
    if value is None:
        return None
    return int(value)


__all__ = ["AppConfig"]
