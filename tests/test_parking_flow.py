import pytest
from datetime import datetime
from email.utils import parsedate_to_datetime

from main.models import Parking, ClientParking


@pytest.mark.parking
def test_enter_parking(client, db):
    parking_before = db.session.get(Parking, 1)
    free_before = parking_before.count_available_places

    response = client.post(
        "/client_parkings",
        data={"client_id": 2, "parking_id": 1},
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["client_id"] == 2
    assert data["parking_id"] == 1
    assert data["time_in"] is not None

    parking_after = db.session.get(Parking, 1)
    assert parking_after.count_available_places == free_before - 1


@pytest.mark.parking
def test_enter_closed_parking(client, db):
    response = client.post(
        "/client_parkings",
        data={"client_id": 1, "parking_id": 2},
    )
    assert response.status_code == 400
    assert "closed" in response.get_json()["error"]


@pytest.mark.parking
def test_enter_parking_no_available_places(client, db):
    parking = db.session.get(Parking, 1)
    parking.count_available_places = 0
    db.session.commit()

    response = client.post(
        "/client_parkings",
        data={"client_id": 2, "parking_id": 1},
    )
    assert response.status_code == 400
    assert "no available places" in response.get_json()["error"]


@pytest.mark.parking
def test_exit_parking(client, db):
    """Выезд: time_out >= time_in, свободных мест +1."""
    parking_before = db.session.get(Parking, 1)
    free_before = parking_before.count_available_places

    log_before = db.session.query(ClientParking).filter_by(
        client_id=1, parking_id=1
    ).first()
    assert log_before is not None
    assert log_before.time_out is None

    response = client.delete(
        "/client_parkings",
        data={"client_id": 1, "parking_id": 1},
        content_type="application/x-www-form-urlencoded",
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["time_out"] is not None

    # Flask сериализует datetime в HTTP-формат (RFC 2822),
    # поэтому используем parsedate_to_datetime, а не fromisoformat
    time_in = parsedate_to_datetime(data["time_in"])
    time_out = parsedate_to_datetime(data["time_out"])
    assert time_out >= time_in

    parking_after = db.session.get(Parking, 1)
    assert parking_after.count_available_places == free_before + 1


@pytest.mark.parking
def test_exit_parking_without_card(client, db):
    enter = client.post(
        "/client_parkings",
        data={"client_id": 2, "parking_id": 1},
    )
    assert enter.status_code == 201

    response = client.delete(
        "/client_parkings",
        data={"client_id": 2, "parking_id": 1},
        content_type="application/x-www-form-urlencoded",
    )
    assert response.status_code == 400
    assert "credit card" in response.get_json()["error"]


@pytest.mark.parking
def test_exit_without_enter(client, db):
    """Выезд без предварительного заезда возвращает 404."""
    response = client.delete(
        "/client_parkings",
        data={"client_id": 2, "parking_id": 1},
        content_type="application/x-www-form-urlencoded",
    )
    assert response.status_code == 404