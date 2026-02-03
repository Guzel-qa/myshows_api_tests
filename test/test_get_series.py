from http import HTTPStatus
import copy
import pytest
import allure
from jsonschema import validate
from helpers.open_file import load_yaml_file
from data.series_list import API_SERIES_STATUS_TO_DB_MAPPING
from config.api_config import BASE_URL


@allure.suite("Get Series /api/v1/series")
class TestGetSeriesTask:
    @pytest.mark.parametrize("insert_series_data",
        [
            "series_data_1.sql", "series_data_2.sql", ""
        ], indirect=True,
        ids=["One_record", "Two_record", "no_file"]
    )
    @allure.title("Получение списка сериалов: успешный сценарий")
    def test_get_series(self, api_session, clear_table, insert_series_data):
        # pylint: disable=unused-argument
        with allure.step("Получаем список сериалов из API"):
            expected_data = insert_series_data
            response = api_session.get(
                BASE_URL + "/api/v1/series",
            )
        with allure.step("Проверяем статус код ответа"):
            assert response.status_code == HTTPStatus.OK, "Статус код должен быть 200"
            data = response.json()
            template = load_yaml_file("get_series.yml")
            validate(instance=data, schema=template)

        with allure.step("Проверяем тело ответа"):
            assert isinstance(data, list), "Ответ должен быть списком"
            print(f"Получено элементов: {len(data)}")
            assert len(data) == len(expected_data)

            for i, (actual_series, expected_series) in enumerate(zip(data, expected_data)):
                print(f"🔍 Проверяю запись {i + 1}: {expected_series['name']}")

                assert actual_series["name"] == expected_series["name"], \
                    f"Имя не совпадает: {actual_series['name']} != {expected_series['name']}"

                assert actual_series["photo"] == expected_series["photo"], \
                    f"Фото не совпадает для {expected_series['name']}"

                assert actual_series["rating"] == expected_series["rating"], \
                    (f"Рейтинг не совпадает: {actual_series['rating']} "
                     f"!= {expected_series['rating']}")

                api_status = actual_series["status"]
                db_status = expected_series["status"]
                expected_db_status = API_SERIES_STATUS_TO_DB_MAPPING.get(api_status)

                assert expected_db_status == db_status, \
                    f"Статус не совпадает для '{expected_series['name']}':\n" \
                    f"  API вернул: '{api_status}' (ожидалось в БД: '{expected_db_status}')\n" \
                    f"  В тестовых данных (БД): '{db_status}'"

                assert actual_series["review"] == expected_series["review"], \
                    (f"Рейтинг не совпадает: {actual_series['review']} "
                     f"!= {expected_series['review']}")
            print(f"✅ Все {len(data)} записи проверены успешно!")


@allure.suite("Put Series /api/v1/series/{series_id}")
class TestPutSeries:

    @allure.title("Параметризированный тест на изменение данных о сериале")
    @pytest.mark.parametrize("param, value",
         [
             ("name", "Sherlock 2"),
             ("photo", "https://i.pinimg.com/736x/66/c1/e2/66c1e29cffb940ef33e773e7c361fa13.jpg"),
             ("rating", 10),
             ("status", "Смотрю"),
             ("review", "Мне очень понравился")
         ], ids=["name", "photo", "rating", "status", "review"])
    def test_put_series(self, api_session, db_connection, insert_and_clear_series, param, value):
        test_data = insert_and_clear_series
        series_id = test_data["id"]
        expected_series = test_data["data"]
        update_data = copy.deepcopy(expected_series)

        db_to_api_status_mapping = {v: k for k, v in API_SERIES_STATUS_TO_DB_MAPPING.items()}
        update_data["status"] = db_to_api_status_mapping.get(
            test_data["status"], test_data["status"]
        )
        update_data[param] = value

        with allure.step("Изменение данных о сериале"):
            response = api_session.put(
                f"{BASE_URL}/api/v1/series/{series_id}",
                json=update_data
            )

        actual_series = response.json()
        with allure.step("Проверяем статус код ответа"):
            assert response.status_code == HTTPStatus.OK, actual_series

        with allure.step("Проверяем тело ответа"):
            assert actual_series[param] == value, (
                f"Поле '{param}' должно быть обновлено на '{value}', "
                f"но получено '{actual_series[param]}'"
            )

            with db_connection.cursor() as cur:
                cur.execute(
                    """
                    SELECT name, photo, rating, status, review
                    FROM series
                    WHERE id = %s
                    """,
                    (series_id,)
                )
                db_row = cur.fetchone()

                # Преобразуем результат в словарь для удобства
                columns = ["name", "photo", "rating", "status", "review"]
                db_data = dict(zip(columns, db_row))
                db_data["status"] = db_to_api_status_mapping.get(
                    db_data["status"], db_data["status"]
                )

                # Проверяем, что поле изменилось в БД
                assert db_data[param] == value, (
                    f"Поле '{param}' в БД должно быть '{value}', "
                    f"но получено '{db_data[param]}'"
                )

                for item in columns:
                    if item != param:
                        assert actual_series[item] == db_data[item], (
                            f"Поле '{param}' не должно было измениться. "
                            f"Было: '{actual_series[param]}', стало: '{db_data[param]}'"
                        )

            assert "id" in actual_series, "Ответ должен содержать ID сериала"
            assert actual_series["id"] == series_id, "ID сериала не должен изменяться"
