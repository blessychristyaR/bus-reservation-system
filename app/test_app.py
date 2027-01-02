import os
import tempfile
from datetime import date, timedelta

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
from app import app  # noqa: E402

DAY = str(date.today() + timedelta(days=2))
TRIP = {"from": "Chennai", "to": "Madurai", "date": DAY, "bus": 1}


def test_pages_load():
    client = app.test_client()
    for url in ("/", "/health", "/manage"):
        assert client.get(url).status_code == 200
    assert client.get("/search", query_string=TRIP).status_code == 200
    assert client.get("/seats", query_string=TRIP).status_code == 200


def test_book_block_and_cancel():
    client = app.test_client()
    data = {**TRIP, "seat": ["5", "6"], "name_5": "Asha", "age_5": "22", "gender_5": "Female",
            "name_6": "Ravi", "age_6": "25", "gender_6": "Male", "phone": "9876543210"}
    booked = client.post("/book", data=data)
    assert booked.status_code == 302
    assert "Seats: 5, 6" in client.get(booked.location).get_data(as_text=True)
    assert client.post("/book", data=data).status_code == 409
    pnr = booked.location.split("pnr=")[1].split("&")[0]
    assert client.get(f"/cancel/{pnr}").status_code == 200
    done = client.post(f"/cancel/{pnr}", data={"reason": "Change of plans"})
    assert "visit again" in done.get_data(as_text=True)
    assert client.get(f"/cancel/{pnr}").status_code == 404
    assert client.post("/book", data=data).status_code == 302


def test_same_city_is_rejected():
    query = {**TRIP, "to": "Chennai"}
    assert app.test_client().get("/search", query_string=query).status_code == 400


def test_admin_needs_password(monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("ADMIN_PASSWORD", "test-only")
    assert client.get("/admin").status_code == 401
    assert client.get("/admin", auth=("admin", "test-only")).status_code == 200


def test_filter_by_type():
    query = {**TRIP, "type": "Non-AC"}
    text = app.test_client().get("/search", query_string=query).get_data(as_text=True)
    assert "Vaigai Express" in text and "Kaveri Travels" not in text



