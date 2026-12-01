import os
import subprocess
import sys
from urllib.parse import urlparse

import pytest


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    pytest.exit("TEST_DATABASE_URL is required for the PostgreSQL test database")
if not TEST_DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg://")):
    pytest.exit("TEST_DATABASE_URL must use PostgreSQL")
if not (urlparse(TEST_DATABASE_URL).path or "").lstrip("/").endswith("_test"):
    pytest.exit("TEST_DATABASE_URL must point to a dedicated database ending with _test")
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], env=os.environ.copy(), capture_output=True, text=True)
if result.returncode:
    pytest.exit(f"Alembic upgrade head failed for TEST_DATABASE_URL: {result.stderr.strip()}")
