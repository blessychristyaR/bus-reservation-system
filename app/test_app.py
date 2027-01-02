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
    data = {**TRIP, "seat": ["5", "6"], "name": "Asha", "phone": "9876543210"}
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
