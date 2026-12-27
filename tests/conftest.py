from datetime import datetime, timedelta, timezone

import pytest

from main.app import create_app
from main.extensions import db as _db
from main.models import Client, Parking, ClientParking


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


@pytest.fixture(scope="function")
def app():
    """Создаёт тестовое приложение и наполняет БД тестовыми данными.

    Внутри фикстуры описано создание тестового клиента, парковки
    и парковочного лога с фиксацией времени въезда.
    """
    app = create_app(TestConfig)

    with app.app_context():
        _db.create_all()

        # Клиент с картой — может оплатить выезд
        client = Client(
            name="Иван",
            surname="Иванов",
            credit_card="1234 5678 9012 3456",
            car_number="А123ВС77",
        )
        # Клиент без карты — проверка отказа оплаты при выезде
        client_no_card = Client(
            name="Пётр",
            surname="Петров",
            credit_card=None,
            car_number="В456ЕК77",
        )
        # Открытая парковка: 5 мест, одно занято активным логом
        parking = Parking(
            address="ул. Ленина, 1",
            opened=True,
            count_places=5,
            count_available_places=4,
        )
        # Закрытая парковка — проверка отказа при заезде
        closed_parking = Parking(
            address="ул. Закрытая, 2",
            opened=False,
            count_places=3,
            count_available_places=3,
        )

        _db.session.add_all([client, client_no_card, parking, closed_parking])
        _db.session.commit()

        # Активный парковочный лог: клиент 1 на парковке 1,
        # time_in зафиксирован, time_out ещё не проставлен.
        log = ClientParking(
            client_id=client.id,
            parking_id=parking.id,
            time_in=datetime.now(timezone.utc) - timedelta(hours=1),
            time_out=None,
        )
        _db.session.add(log)
        _db.session.commit()

        yield app

        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    """Flask test client для запросов к приложению."""
    return app.test_client()


@pytest.fixture()
def db(app):
    """Доступ к БД внутри контекста приложения."""
    with app.app_context():
        yield _db