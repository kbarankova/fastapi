"""
Скрипт заполнения БД parking.db тестовыми данными.

Запуск из корня hw/:
    python fill_db.py

Скрипт идемпотентен: повторный запуск не создаёт дубликаты —
если данные уже есть, он ничего не добавляет.
"""
from datetime import datetime, timedelta, timezone

from main.app import create_app
from main.extensions import db
from main.models import Client, Parking, ClientParking


def fill_db():
    app = create_app()

    with app.app_context():
        db.create_all()

        # Если данные уже есть — не дублируем
        if db.session.query(Client).count() > 0:
            print("БД уже заполнена. Пропускаем.")
            return

        # ---------- Клиенты ----------
        clients = [
            Client(
                name="Иван",
                surname="Иванов",
                credit_card="1234 5678 9012 3456",
                car_number="А123ВС77",
            ),
            Client(
                name="Пётр",
                surname="Петров",
                credit_card=None,               # без карты — не сможет выехать
                car_number="В456ЕК77",
            ),
            Client(
                name="Анна",
                surname="Сидорова",
                credit_card="1111 2222 3333 4444",
                car_number="С789ОР77",
            ),
            Client(
                name="Мария",
                surname="Кузнецова",
                credit_card="9876 5432 1098 7654",
                car_number="М321НР77",
            ),
        ]
        db.session.add_all(clients)

        # ---------- Парковки ----------
        parkings = [
            Parking(
                address="ул. Ленина, 1",
                opened=True,
                count_places=10,
                count_available_places=8,   # 2 места заняты логами
            ),
            Parking(
                address="пр. Мира, 10",
                opened=True,
                count_places=5,
                count_available_places=5,
            ),
            Parking(
                address="ул. Закрытая, 2",
                opened=False,               # закрытая парковка
                count_places=3,
                count_available_places=3,
            ),
            Parking(
                address="ул. Пушкина, 15",
                opened=True,
                count_places=20,
                count_available_places=19,  # 1 место занято
            ),
        ]
        db.session.add_all(parkings)
        db.session.commit()

        # ---------- Логи въезда / выезда ----------
        now = datetime.now(timezone.utc)

        logs = [
            # Активный лог: клиент 1 на парковке 1, ещё не выехал
            ClientParking(
                client_id=clients[0].id,
                parking_id=parkings[0].id,
                time_in=now - timedelta(hours=2),
                time_out=None,
            ),
            # Завершённый лог: клиент 3 уже выехал с парковки 1
            ClientParking(
                client_id=clients[2].id,
                parking_id=parkings[0].id,
                time_in=now - timedelta(hours=5),
                time_out=now - timedelta(hours=4),
            ),
            # Активный лог: клиент 4 на парковке 4
            ClientParking(
                client_id=clients[3].id,
                parking_id=parkings[3].id,
                time_in=now - timedelta(minutes=30),
                time_out=None,
            ),
        ]
        db.session.add_all(logs)
        db.session.commit()

        print("БД успешно заполнена:")
        print(f"  клиентов:  {db.session.query(Client).count()}")
        print(f"  парковок:  {db.session.query(Parking).count()}")
        print(f"  логов:     {db.session.query(ClientParking).count()}")


if __name__ == "__main__":
    fill_db()