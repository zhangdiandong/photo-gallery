import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_TMP_DATA = tempfile.mkdtemp(prefix="gallery_test_")
os.environ["GALLERY_DATA_DIR"] = _TMP_DATA

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def data_dir():
    return Path(_TMP_DATA)


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(_TMP_DATA, ignore_errors=True)