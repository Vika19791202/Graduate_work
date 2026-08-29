import allure
import pytest
import requests

from requests.cookies import RequestsCookieJar
from config.credentials import Credentials


REQUEST_TIMEOUT = 10


def _create_auth_session():
    session = requests.Session()
    cookie_jar = RequestsCookieJar()
    cookie_jar.set(
        name="api_token",
        value=Credentials.AUTH_TOKEN,
        domain="shop.mts.ru",
        path="/",
    )
    session.cookies = cookie_jar
    return session


@pytest.mark.api
class TestCartAPI:

    @allure.title("Добавление товара в корзину")
    def test_add_to_cart(self):
        session = _create_auth_session()
        url = "https://shop.mts.ru/api/v1/cart/add"
        payload = {"id": "678648", "quantity": 1}

        response = session.post(
            url, json=payload, timeout=REQUEST_TIMEOUT
        )

        allure.attach(
            response.text,
            f"Response (Status: {response.status_code})",
            allure.attachment_type.TEXT,
        )

        assert response.status_code in [200, 201], (
            f"Bad status: {response.status_code}"
        )

    @allure.title("Получение содержимого корзины (Авторизованный)")
    def test_get_cart(self):
        session = _create_auth_session()
        url = "https://shop.mts.ru/api/v1/cart"

        response = session.get(url)
        allure.attach(
            response.text,
            f"Response (Status: {response.status_code})",
            allure.attachment_type.TEXT,
        )

        assert response.status_code == 200, (
            f"Expected 200, got {response.status_code}"
        )

        try:
            data = response.json()
            assert "items" in data, (
                "В ответе отсутствует список товаров (items)"
            )
            assert "price" in data, "В ответе отсутствует цена (price)"
            assert isinstance(data["items"], list), (
                "Поле items должно быть списком"
            )
        except ValueError:
            assert False, "Ответ не является валидным JSON"

    @allure.title("Добавление несуществующего товара (Негативный тест)")
    def test_add_non_existent_product(self):
        session = _create_auth_session()
        url = "https://shop.mts.ru/api/v1/cart/add"
        payload = {"id": "999999999999", "quantity": 1}

        response = session.post(
            url,
            json=payload,
            timeout=REQUEST_TIMEOUT
        )
        allure.attach(
            response.text,
            f"Response (Status: {response.status_code})",
            allure.attachment_type.TEXT,
        )

        assert response.status_code >= 400, (
            f"Ожидался код ошибки (>=400), получен "
            f"{response.status_code}"
        )

    @allure.title("Проверка доступа без токена (Сценарий 'Гость')")
    def test_unauthorized_access(self):
        session = requests.Session()
        url = "https://shop.mts.ru/api/v1/cart"

        response = session.get(
            url, timeout=REQUEST_TIMEOUT
        )
        allure.attach(
            response.text,
            f"Response (Status: {response.status_code})",
            allure.attachment_type.TEXT,
        )

        assert response.status_code == 200, (
            f"Ожидался 200 для гостя, получен "
            f"{response.status_code}"
        )

        try:
            data = response.json()
            assert "items" in data, "У гостя нет поля items"
            assert len(data["items"]) == 0, (
                "У гостя в корзине не должно быть товаров"
            )
            assert data["price"] == 0, (
                "У гостя цена корзины должна быть 0"
            )
        except ValueError:
            assert False, "Ответ не является валидным JSON"

    @allure.title("Удаление товара из корзины")
    def test_remove_from_cart(self):
        session = _create_auth_session()
        product_id = "678648"
        add_url = "https://shop.mts.ru/api/v1/cart/add"
        add_payload = {"id": product_id, "quantity": 1}
        add_response = session.post(
            add_url,
            json=add_payload,
            timeout=REQUEST_TIMEOUT
        )
        allure.attach(
            add_response.text,
            f"Add Response (Status: {add_response.status_code})",
            allure.attachment_type.TEXT,
        )
        assert add_response.status_code in [200, 201], (
            f"Не удалось добавить товар: "
            f"{add_response.status_code}"
        )
        try:
            add_data = add_response.json()
            cart_item_id = (
                add_data["personalCart"]["items"][0]["cartItemId"]
            )
            allure.attach(
                str(cart_item_id),
                "Извлечённый cartItemId из personalCart.items",
                allure.attachment_type.TEXT,
            )

        except (KeyError, IndexError, ValueError) as e:
            assert False, (
                f"Ошибка извлечения cartItemId: {str(e)}\n"
                f"Тело ответа: {add_response.text}"
            )
        remove_url = (
            f"https://shop.mts.ru/api/v1/baskets/current/items/"
            f"{cart_item_id}"
        )
        remove_response = session.delete(
            remove_url, timeout=REQUEST_TIMEOUT
        )
        allure.attach(
            remove_response.text,
            f"Remove Response (Status: {remove_response.status_code})",
            allure.attachment_type.TEXT,
        )
        assert remove_response.status_code in [200, 204], (
            f"Ожидался статус 200 или 204, получен: "
            f"{remove_response.status_code}"
        )
        get_cart_url = "https://shop.mts.ru/api/v1/cart"
        get_cart_response = session.get(
            get_cart_url, timeout=REQUEST_TIMEOUT
        )

        allure.attach(
            get_cart_response.text,
            f"Get Cart After Remove (Status: "
            f"{get_cart_response.status_code})",
            allure.attachment_type.TEXT,
        )

        assert get_cart_response.status_code == 200, (
            "Не удалось получить корзину после удаления"
        )

        cart_data = get_cart_response.json()
        assert len(cart_data["items"]) == 0, (
            "Товар остался в корзине после удаления"
        )
        assert cart_data["price"] == 0, (
            "Цена корзины не обнулилась после удаления"
        )
