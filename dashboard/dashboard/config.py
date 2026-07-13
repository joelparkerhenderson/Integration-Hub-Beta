import logging
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env", override=False)

_config_log = logging.getLogger(__name__)

# Azure credentials
AZURE_TENANT_ID = os.getenv("AZURE_TENANT_ID", "")
AZURE_CLIENT_ID = os.getenv("AZURE_CLIENT_ID", "")
AZURE_CLIENT_SECRET = os.getenv("AZURE_CLIENT_SECRET", "")
AZURE_SUBSCRIPTION_ID = os.getenv("AZURE_SUBSCRIPTION_ID", "")

# Application Insights resource ID — used to scope Log Analytics KQL queries to this
# environment only (important when multiple environments share one workspace).
AZURE_APP_INSIGHTS_RESOURCE_ID = os.getenv("AZURE_APP_INSIGHTS_RESOURCE_ID", "")

# Azure Service Bus
AZURE_RESOURCE_GROUP = os.getenv("AZURE_RESOURCE_GROUP", "")
AZURE_SERVICE_BUS_NAMESPACE = os.getenv("AZURE_SERVICE_BUS_NAMESPACE", "")

# Environment label derived from AZURE_RESOURCE_GROUP.
# Pattern: UK-South-DHCW-IntHub-{ENV}-App-RG → extracts {ENV} (e.g. TST, DEV, PRD).
# Returns empty string if the RG value is absent or doesn't match the expected pattern.
_raw_environment: str = (
    AZURE_RESOURCE_GROUP.split("-IntHub-")[1].split("-")[0].upper() if "-IntHub-" in AZURE_RESOURCE_GROUP else ""
)

# Optional friendly-name mapping for the navbar environment label.
# Set ENVIRONMENT_LABEL_MAP in .env as comma-separated CODE:Label pairs, e.g.:
#   ENVIRONMENT_LABEL_MAP=TST:TESTING,PRD:PRODUCTION,PPD:PRE-PROD
# Any code not listed falls back to the raw value extracted from AZURE_RESOURCE_GROUP.
_label_map_raw = os.getenv("ENVIRONMENT_LABEL_MAP", "")
ENVIRONMENT_LABEL_MAP: dict[str, str] = {
    k.strip().upper(): v.strip() for pair in _label_map_raw.split(",") if ":" in pair for k, v in (pair.split(":", 1),)
}

ENVIRONMENT_LABEL: str = ENVIRONMENT_LABEL_MAP.get(_raw_environment, _raw_environment)

# Colour name → hex lookup for the environment indicator dot in the navbar.
# Uses the project's established accent palette. Raw hex values (e.g. #ff0000) are
# also accepted directly in ENVIRONMENT_COLOR_MAP and will pass through unchanged.
_COLOUR_NAMES: dict[str, str] = {
    "green": "#22c55e",
    "red": "#ef4444",
    "amber": "#f59e0b",
    "orange": "#f59e0b",
    "purple": "#a855f7",
    "blue": "#3b82f6",
    "cyan": "#06b6d4",
    "teal": "#14b8a6",
    "yellow": "#facc15",
    "white": "#f1f5f9",
    "grey": "#94a3b8",
    "gray": "#94a3b8",
}

# Default colours per environment code — used when no ENVIRONMENT_COLOR_MAP entry exists.
_ENVIRONMENT_COLOR_DEFAULTS: dict[str, str] = {
    "DEV": "green",
    "TST": "purple",
    "UAT": "amber",
    "DTE": "green",
    "LOAD": "cyan",
    "PPD": "red",
    "PRD": "red",
    "DR": "amber",
}

# Optional per-environment colour overrides.
# Set ENVIRONMENT_COLOR_MAP in .env as comma-separated CODE:colourname pairs, e.g.:
#   ENVIRONMENT_COLOR_MAP=TST:purple,PRD:red,DEV:green
# Use colour names from the list above, or a raw hex value (e.g. TST:#c026d3).
# Any code not listed falls back to the built-in defaults above.
_color_map_raw = os.getenv("ENVIRONMENT_COLOR_MAP", "")
_color_map_overrides: dict[str, str] = {
    k.strip().upper(): v.strip() for pair in _color_map_raw.split(",") if ":" in pair for k, v in (pair.split(":", 1),)
}


def _resolve_colour(name: str) -> str:
    """Convert a colour name or raw hex string to a hex colour value."""
    stripped = name.strip().lower()
    if stripped.startswith("#"):
        return stripped
    return _COLOUR_NAMES.get(stripped, "#94a3b8")  # fallback: muted grey


_env_colour_name: str = _color_map_overrides.get(
    _raw_environment,
    _ENVIRONMENT_COLOR_DEFAULTS.get(_raw_environment, "grey"),
)
ENVIRONMENT_COLOR: str = _resolve_colour(_env_colour_name)

# Azure Log Analytics
AZURE_LOG_ANALYTICS_WORKSPACE_ID = os.getenv("AZURE_LOG_ANALYTICS_WORKSPACE_ID", "")

# Azure Container Apps
AZURE_CONTAINER_APPS_ENVIRONMENT = os.getenv("AZURE_CONTAINER_APPS_ENVIRONMENT", "")
AZURE_CONTAINER_APPS_RESOURCE_GROUP = os.getenv("AZURE_CONTAINER_APPS_RESOURCE_GROUP", AZURE_RESOURCE_GROUP)

# Flask
FLASK_DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"


def _resolve_flask_secret_key() -> str:
    """Resolve the Flask session-signing key without a shipped default.

    Flask signs session cookies with this key; a known constant lets anyone
    forge/modify sessions. Previously it fell back to a hardcoded value
    ("dev-secret-key-change-in-production") that is also published in the
    README, so any deployment missing the env var silently used a public key.

    Policy:
      * If FLASK_SECRET_KEY is set (non-blank), use it.
      * Otherwise, in local/dev only (FLASK_DEBUG=true or DEMO_MODE=true),
        generate a random ephemeral key so developers can run without config.
        Sessions do not survive a restart, which is fine for dev.
      * Otherwise (production), fail fast at startup rather than boot insecure.
    """
    key = os.getenv("FLASK_SECRET_KEY", "").strip()
    if key:
        return key

    is_dev = FLASK_DEBUG or os.getenv("DEMO_MODE", "false").lower() == "true"
    if is_dev:
        _config_log.warning(
            "FLASK_SECRET_KEY is not set; generating an ephemeral random key for "
            "local/dev use. Sessions will not persist across restarts. Set "
            "FLASK_SECRET_KEY in any shared or production environment."
        )
        return secrets.token_urlsafe(32)

    raise RuntimeError(
        "FLASK_SECRET_KEY environment variable is not set. Refusing to start with "
        "a default/guessable session-signing key. Set FLASK_SECRET_KEY to a strong "
        "random secret (e.g. `python -c \"import secrets; print(secrets.token_urlsafe(32))\"`)."
    )


FLASK_SECRET_KEY = _resolve_flask_secret_key()

# Alert thresholds
QUEUE_WARNING_THRESHOLD = int(os.getenv("QUEUE_WARNING_THRESHOLD", "10"))
QUEUE_CRITICAL_THRESHOLD = int(os.getenv("QUEUE_CRITICAL_THRESHOLD", "50"))
DLQ_WARNING_THRESHOLD = int(os.getenv("DLQ_WARNING_THRESHOLD", "1"))

# Cache TTL in seconds for /api/status
API_CACHE_TTL = int(os.getenv("API_CACHE_TTL", "30"))

# Demo / simulation mode — returns synthetic data, no Azure credentials needed
DEMO_MODE = os.getenv("DEMO_MODE", "false").lower() == "true"

# Language — "en" (English) or "cy" (Welsh / Cymraeg)
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "en")
ALERT_EMAIL_ENABLED = os.getenv("ALERT_EMAIL_ENABLED", "false").lower() == "true"
ALERT_EMAIL_TO = os.getenv("ALERT_EMAIL_TO", "")
ALERT_EMAIL_FROM = os.getenv("ALERT_EMAIL_FROM", "")
ACS_CONNECTION_STRING = os.getenv("ACS_CONNECTION_STRING", "")

# UI
SPLASH_SCREEN_ENABLED = os.getenv("SPLASH_SCREEN_ENABLED", "true").lower() == "true"
