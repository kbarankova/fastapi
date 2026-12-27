import pytest


@pytest.mark.parking
def test_reenter_parking_same_client(client, db):
    """
    Повторный заезд того же клиента на ту же парковку → 400.
    Проверяет unique_client_parking (client_id, parking_id).

    В фикстуре клиент id=1 уже на парковке id=1 (активный лог),
    поэтому POST для него сразу упадёт с 400.
    """
    response = client.post(
        "/client_parkings",
        data={"client_id": 1, "parking_id": 1},
    )
    assert response.status_code == 400
    assert "already parked here" in response.get_json()["error"]


@pytest.mark.parking
def test_delete_client_parking_without_params(client, db):
    """DELETE /client_parkings без client_id/parking_id → 400."""
    response = client.delete("/client_parkings")
    assert response.status_code == 400
    assert "обязательны" in response.get_json()["error"]


@pytest.mark.parking
def test_create_client_without_card_cannot_exit(client, db):
    """
    POST /clients без credit_card создаёт клиента,
    но выехать с парковки он не сможет (оплата не проходит).
    """
    # 1. Создаём клиента без карты
    response = client.post(
        "/clients",
        data={
            "name": "Борис",
            "surname": "Безкартов",
            "car_number": "Е777КХ77",
        },
    )
    assert response.status_code == 201
    new_client = response.get_json()
    assert new_client["credit_card"] is None
    client_id = new_client["id"]

    # 2. Заезжаем на парковку id=1 (открыта, есть места) — при заезде карта не нужна
    enter = client.post(
        "/client_parkings",
        data={"client_id": client_id, "parking_id": 1},
    )
    assert enter.status_code == 201

    # 3. Пытаемся выехать — должен быть 400 из-за отсутствия карты
    exit_response = client.delete(
        "/client_parkings",
        data={"client_id": client_id, "parking_id": 1},
        content_type="application/x-www-form-urlencoded",
    )
    assert exit_response.status_code == 400
    assert "credit card" in exit_response.get_json()["error"]
