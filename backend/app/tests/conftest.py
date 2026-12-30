import os
import tempfile
from pathlib import Path

_tmp_dir = tempfile.mkdtemp(prefix="researchpilot_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_dir) / 'test.db'}"
os.environ["UPLOAD_DIR"] = str(Path(_tmp_dir) / "uploads")
os.environ["SECRET_KEY"] = "test-secret-key-at-least-32-characters-long"
os.environ["APP_ENV"] = "development"
os.environ["GEMINI_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""
os.environ["OPENROUTER_API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402
import pytest  # noqa: E402

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def auth_headers(client: TestClient, email: str = "scholar@university.edu", password: str = "StrongPass123!"):
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Dr. Test Scholar", "password": password, "institution": "Test Univ"},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, resp.json()["user"]


def make_sample_pdf_bytes(text: str = "Introduction\nAgentic AI systems support literature synthesis and citation verification.") -> bytes:
    """Create a valid minimal PDF using reportlab (clearly labeled test fixture)."""
    import io
    from reportlab.lib.pagesizes import LETTER
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=LETTER)
    y = 740
    for line in text.splitlines():
        c.drawString(72, y, line)
        y -= 18
    c.save()
    return buf.getvalue()
