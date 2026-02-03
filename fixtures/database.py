import os
import allure
import psycopg
from dotenv import load_dotenv
import pytest
from data.series_list import TEST_SERIES
from helpers.open_file import load_sql_file


load_dotenv()


@pytest.fixture(scope="session")
def db_connection():
    db_params = {
        "host": os.getenv("DB_HOST"),
        "port": os.getenv("DB_PORT"),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD")
    }
    conn = None
    try:
        with allure.step("Подключение к БД установлено"):
            conn = psycopg.connect(**db_params)
            print("\n✅ Подключение к БД установлено")
            yield conn
    except Exception as e:
        print(f"\n❌ Ошибка подключения: {e}")
        raise
    finally:
        with allure.step("Соединение с БД закрыто"):
            if conn is not None and not conn.closed:
                conn.close()
                print("\n🔌 Соединение с БД закрыто")


@pytest.fixture()
def clear_table(db_connection):
    """Удаляет данные из таблицы о сериалах ДО и ПОСЛЕ теста"""
    table_name = "series"
    with allure.step(f"Удаление данных из таблицы {table_name} до теста"):
        with db_connection.cursor() as cur:
            cur.execute(f"TRUNCATE TABLE {table_name} RESTART IDENTITY CASCADE;")
            db_connection.commit()
        print(f"✅ [ДО] База данных: {table_name} удалена")

    yield

    with allure.step(f"Удаление данных  из таблицы {table_name} после теста"):
        with db_connection.cursor() as cur:
            cur.execute(f"TRUNCATE TABLE {table_name} RESTART IDENTITY CASCADE;")
            db_connection.commit()
        print(f"✅ [ПОСЛЕ] База данных: {table_name} удалена")


@pytest.fixture()
def insert_series_data(request, db_connection):
    """Добавляет тестовые данные о сериалах"""
    with allure.step("Добавление данных в таблицу для выполнения теста"):
        if hasattr(request, "param"):
            if request.param == "" or request.param is None:
                print(f"ℹ️Специальный параметр: {request.param} - в БД нет записей")
                yield []
            else:
                sql_script = load_sql_file(request.param)
                with db_connection.cursor() as cur:
                    cur.execute(sql_script)
                db_connection.commit()
                with db_connection.cursor() as cur:
                    cur.execute("SELECT * FROM series ORDER BY id")
                    rows = cur.fetchall()
                    columns = ["id", "name", "photo", "rating", "status", "review"]
                    test_series_from_file = [dict(zip(columns, row)) for row in rows]

                print(f"✅ В БД добавлено {len(TEST_SERIES)} записи")
                yield test_series_from_file

        else:
            with db_connection.cursor() as cur:
                for series in TEST_SERIES:
                    cur.execute(
                        """
                        INSERT INTO series (name, photo, rating, status,review)
                        VALUES (%s, %s, %s, %s, %s);
                        """,
                        (series["name"], series["photo"], series["rating"], series["status"],
                         series["review"]),
                    )
            db_connection.commit()
            print(f"✅ В БД добавлено {len(TEST_SERIES)} записи")
            yield TEST_SERIES


@pytest.fixture()
def insert_and_clear_series(db_connection):
    """Добавляет тестовые данные о сериалах и удаляет их после теста"""
    with allure.step("Добавление данных в таблицу для выполнения теста"):
        with db_connection.cursor() as cur:
            series = TEST_SERIES[0]  # Используем первый элемент
            cur.execute(
                """
                INSERT INTO series (name, photo, rating, status, review)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (series["name"], series["photo"], series["rating"],
                 series["status"], series["review"]),
            )
            inserted_id = cur.fetchone()[0]
        db_connection.commit()
        print(f"✅ Запись {inserted_id} добавлена в базу данных")

    yield {
        "id": inserted_id,
        "data": series,
        "status": series["status"],
    }

    with allure.step("Удаление созданной записи из таблицы"):

        with db_connection.cursor() as cur:
            cur.execute("DELETE FROM series WHERE id = %s", (inserted_id,))
        db_connection.commit()
        print(f"✅ Запись {inserted_id} удалена из базы данных")
