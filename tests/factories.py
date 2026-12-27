import factory
from factory import Faker, LazyAttribute
from factory.fuzzy import FuzzyChoice, FuzzyInteger

from main.extensions import db
from main.models import Client, Parking


class ClientFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Фабрика для модели Client."""

    class Meta:
        model = Client
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = "flush"  # добавляет объект в сессию без commit

    name = Faker("first_name")
    surname = Faker("last_name")
    # Либо есть карта, либо нет (None) — 50/50
    credit_card = FuzzyChoice(
        [
            None,
            "1234 5678 9012 3456",
            "1111 2222 3333 4444",
            "9876 5432 1098 7654",
        ]
    )
    car_number = Faker("bothify", text="??###??")  # две буквы, три цифры, две буквы


class ParkingFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Фабрика для модели Parking."""

    class Meta:
        model = Parking
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = "flush"

    address = Faker("address")
    opened = FuzzyChoice([True, False])
    count_places = FuzzyInteger(10, 100)
    # Свободных мест — столько же, сколько всего (или меньше)
    count_available_places = LazyAttribute(lambda o: o.count_places)
