def test_create_parking(client, db):
    """POST /parkings создаёт новую парковочную зону и возвращает 201."""
    response = client.post(
        "/parkings",
        data={
            "address": "пр. Мира, 10",
            "count_places": 10,
        },
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["address"] == "пр. Мира, 10"
    assert data["count_places"] == 10
    assert data["count_available_places"] == 10
    assert data["opened"] is True
    assert "id" in data


def test_create_parking_without_address(client):
    """POST /parkings без address возвращает 400."""
    response = client.post("/parkings", data={"count_places": 5})
    assert response.status_code == 400
