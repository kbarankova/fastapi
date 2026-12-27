from datetime import UTC, datetime

from flask import Flask, jsonify, request

from .extensions import db


def create_app(config_object=None):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///parking.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if config_object is not None:
        app.config.from_object(config_object)

    # Отложенная инициализация
    db.init_app(app)

    # Импорт моделей внутри фабрики — без циклического импорта
    from .models import Client, ClientParking, Parking

    with app.app_context():
        db.create_all()

    @app.teardown_appcontext
    def shutdown_session(exception=None):
        db.session.remove()

    # ---------- Тестовый роут ----------
    @app.route("/test_route")
    def math_route():
        """Тестовый роут для расчёта квадрата числа"""
        number = request.args.get("number", default=0, type=int)
        return jsonify(number**2)

    # ---------- Клиенты ----------
    @app.route("/clients", methods=["GET"])
    def get_clients_handler():
        """GET /clients — список всех клиентов"""
        clients = db.session.query(Client).all()
        return jsonify([c.to_json() for c in clients]), 200

    @app.route("/clients/<int:client_id>", methods=["GET"])
    def get_client_handler(client_id: int):
        """GET /clients/<id> — информация клиента по ID"""
        client = db.session.get(Client, client_id)
        if client is None:
            return jsonify({"error": "client not found"}), 404
        return jsonify(client.to_json()), 200

    @app.route("/clients", methods=["POST"])
    def create_client_handler():
        """POST /clients — создать нового клиента"""
        name = request.form.get("name")
        surname = request.form.get("surname")
        credit_card = request.form.get("credit_card")
        car_number = request.form.get("car_number")

        if not name or not surname:
            return jsonify({"error": "name и surname обязательны"}), 400

        new_client = Client(
            name=name,
            surname=surname,
            credit_card=credit_card,
            car_number=car_number,
        )
        db.session.add(new_client)
        db.session.commit()
        return jsonify(new_client.to_json()), 201

    # ---------- Парковки ----------
    @app.route("/parkings", methods=["POST"])
    def create_parking_handler():
        """POST /parkings — создать новую парковочную зону"""
        address = request.form.get("address")
        count_places_raw = request.form.get("count_places")
        opened_raw = request.form.get("opened", "true")

        if not address or count_places_raw is None:
            return jsonify({"error": "address и count_places обязательны"}), 400
        try:
            count_places = int(count_places_raw)
        except ValueError:
            return jsonify({"error": "count_places должен быть целым"}), 400
        if count_places < 0:
            return jsonify({"error": "count_places не может быть отрицательным"}), 400

        new_parking = Parking(
            address=address,
            opened=opened_raw.lower() in ("1", "true", "yes"),
            count_places=count_places,
            count_available_places=count_places,
        )
        db.session.add(new_parking)
        db.session.commit()
        return jsonify(new_parking.to_json()), 201

    @app.route("/parkings", methods=["GET"])
    def get_parkings_handler():
        """GET /parkings — список всех парковок (вспомогательный)"""
        parkings = db.session.query(Parking).all()
        return jsonify([p.to_json() for p in parkings]), 200

    @app.route("/parkings/<int:parking_id>", methods=["GET"])
    def get_parking_handler(parking_id: int):
        parking = db.session.get(Parking, parking_id)
        if parking is None:
            return jsonify({"error": "parking not found"}), 404
        return jsonify(parking.to_json()), 200

    # ---------- Въезд / выезд ----------
    @app.route("/client_parkings", methods=["POST"])
    def enter_parking_handler():
        """
        POST /client_parkings — заезд на парковку.
        Тело: client_id, parking_id.
        Проверки: парковка открыта, есть свободные места.
        Действия: фиксируется дата заезда, count_available_places -= 1.
        """
        client_id, parking_id, err = _parse_client_parking_ids()
        if err is not None:
            return err

        client = db.session.get(Client, client_id)
        parking = db.session.get(Parking, parking_id)

        if client is None:
            return jsonify({"error": "client not found"}), 404
        if parking is None:
            return jsonify({"error": "parking not found"}), 404
        if not parking.opened:
            return jsonify({"error": "parking is closed"}), 400
        if parking.count_available_places <= 0:
            return jsonify({"error": "no available places"}), 400

        # Уникальность пары (client_id, parking_id) — проверяем вручную,
        # чтобы вернуть понятный 400 вместо IntegrityError
        existing = (
            db.session.query(ClientParking)
            .filter_by(client_id=client_id, parking_id=parking_id)
            .first()
        )
        if existing is not None:
            return jsonify({"error": "client already parked here"}), 400

        log = ClientParking(
            client_id=client_id,
            parking_id=parking_id,
            time_in=datetime.now(UTC),
        )
        db.session.add(log)
        parking.count_available_places -= 1
        db.session.commit()
        return jsonify(log.to_json()), 201

    @app.route("/client_parkings", methods=["DELETE"])
    def exit_parking_handler():
        """
        DELETE /client_parkings — выезд с парковки.
        Тело / query: client_id, parking_id.
        Порядок проверок:
          1) клиент существует        -> иначе 404
          2) лог парковки существует  -> иначе 404
          3) выезд ещё не было        -> иначе 400
          4) у клиента есть карта     -> иначе 400 (оплата)
        Действия: time_out = utcnow, count_available_places += 1.
        """
        client_id, parking_id, err = _parse_client_parking_ids()
        if err is not None:
            return err

        client = db.session.get(Client, client_id)
        if client is None:
            return jsonify({"error": "client not found"}), 404

        # Сначала ищем лог: если клиент не был на парковке,
        # оплачивать нечего — возвращаем 404
        log = (
            db.session.query(ClientParking)
            .filter_by(client_id=client_id, parking_id=parking_id)
            .first()
        )
        if log is None:
            return jsonify({"error": "client is not parked here"}), 404
        if log.time_out is not None:
            return jsonify({"error": "client already exited"}), 400

        # Рекомендация: при выезде производим оплату — проверяем карту
        if not client.credit_card:
            return jsonify({"error": "client has no credit card"}), 400

        log.time_out = datetime.now(UTC)

        parking = db.session.get(Parking, parking_id)
        if parking is not None:
            parking.count_available_places += 1

        # В реальном проекте здесь — списание с карты клиента
        db.session.commit()
        return jsonify(log.to_json()), 200

    # ---------- Вспомогательная функция ----------
    def _parse_client_parking_ids():
        """Достаёт client_id и parking_id из form или query-строки."""
        client_id_raw = request.form.get("client_id") or request.args.get("client_id")
        parking_id_raw = request.form.get("parking_id") or request.args.get(
            "parking_id"
        )

        if client_id_raw is None or parking_id_raw is None:
            return (
                None,
                None,
                (jsonify({"error": "client_id и parking_id обязательны"}), 400),
            )
        try:
            return int(client_id_raw), int(parking_id_raw), None
        except ValueError:
            return (
                None,
                None,
                (jsonify({"error": "client_id и parking_id должны быть целыми"}), 400),
            )

    return app
