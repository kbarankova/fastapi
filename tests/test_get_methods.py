import pytest


@pytest.mark.parametrize(
    "url",
    [
        "/clients",
        "/clients/1",
        "/parkings",
        "/parkings/1",
        "/test_route?number=5",
    ],
)
def test_get_methods_return_200(client, url):
    """Все GET-методы должны возвращать код 200."""
    response = client.get(url)
    assert response.status_code == 200, f"{url} вернул {response.status_code}"
