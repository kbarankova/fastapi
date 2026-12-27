def test_create_client(client, db):
    """POST /clients создаёт нового клиента и возвращает 201."""
    response = client.post(
        "/clients",
        data={
            "name": "Анна",
            "surname": "Сидорова",
            "credit_card": "1111 2222 3333 4444",
            "car_number": "С789ОР77",
        },
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["name"] == "Анна"
    assert data["surname"] == "Сидорова"
    assert data["credit_card"] == "1111 2222 3333 4444"
    assert data["car_number"] == "С789ОР77"
    assert "id" in data


def test_create_client_without_required_fields(client):
    """POST /clients без name/surname возвращает 400."""
    response = client.post("/clients", data={"name": "ТолькоИмя"})
    assert response.status_code == 400
