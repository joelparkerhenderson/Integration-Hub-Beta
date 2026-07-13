import os

# The dashboard now refuses to start in a non-dev environment without an
# explicit FLASK_SECRET_KEY (no shipped default). Several test modules import
# `dashboard.app` / `dashboard.config` at collection time, so provide a
# deterministic key before any of them are imported.
os.environ.setdefault("FLASK_SECRET_KEY", "test-secret-key")
