from sqlalchemy import func

from main.extensions import db
from main.models import Client, Parking
from tests.factories import ClientFactory, ParkingFactory


def test_create_client_via_factory(client, db):
    """Дубликат test_create_client, но через ClientFactory."""
    count_before = db.session.query(func.count(Client.id)).scalar()

    new_client = ClientFactory()

    count_after = db.session.query(func.count(Client.id)).scalar()
    assert count_after == count_before + 1

    # Проверяем, что запись реально в БД и получила id
    saved = db.session.get(Client, new_client.id)
    assert saved is not None
    assert saved.id is not None
    assert saved.name == new_client.name
    assert saved.surname == new_client.surname
    assert saved.car_number == new_client.car_number


def test_create_parking_via_factory(client, db):
    """Дубликат test_create_parking, но через ParkingFactory."""
    count_before = db.session.query(func.count(Parking.id)).scalar()

    new_parking = ParkingFactory()

    count_after = db.session.query(func.count(Parking.id)).scalar()
    assert count_after == count_before + 1

    saved = db.session.get(Parking, new_parking.id)
    assert saved is not None
    assert saved.id is not None
    assert saved.address == new_parking.address
    assert saved.opened == new_parking.opened
    assert saved.count_places == new_parking.count_places
    # LazyAttribute: свободных мест столько же, сколько всего
    assert saved.count_available_places == saved.count_places


def test_create_client_via_api_with_factory_data(client, db):
    """
    Дополнительно: используем ClientFactory для генерации данных
    и отправляем их в POST /clients — проверяем, что API принимает
    сгенерированные значения.
    """
    fake_client = ClientFactory.build()   # build — без сохранения в БД

    response = client.post(
        "/clients",
        data={
            "name": fake_client.name,
            "surname": fake_client.surname,
            "credit_card": fake_client.credit_card,
            "car_number": fake_client.car_number,
        },
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["id"] is not None
    assert data["name"] == fake_client.name
    assert data["surname"] == fake_client.surname


def test_create_parking_via_api_with_factory_data(client, db):
    """Аналогично для парковки: ParkingFactory → POST /parkings."""
    fake_parking = ParkingFactory.build()

    response = client.post(
        "/parkings",
        data={
            "address": fake_parking.address,
            "count_places": fake_parking.count_places,
            "opened": "true" if fake_parking.opened else "false",
        },
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["id"] is not None
    assert data["address"] == fake_parking.address
    assert data["count_places"] == fake_parking.count_places