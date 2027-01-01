import os
import tempfile

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
from app import app  # noqa: E402


def test_health():
    assert app.test_client().get("/health").status_code == 200


def test_same_seat_cannot_be_booked_twice():
    client = app.test_client()
    data = {"bus": 1, "seat": 5, "name": "Asha"}
    assert client.post("/book", data=data).status_code == 302
    assert client.post("/book", data=data).status_code == 409


def test_search_shows_only_the_chosen_route():
    page = app.test_client().get("/?from=Trichy&to=Madurai").get_data(as_text=True)
    assert "<h3>Trichy to Madurai</h3>" in page
    assert "<h3>Trichy to Chennai</h3>" not in page
