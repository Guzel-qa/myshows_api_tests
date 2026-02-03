import json
import allure
import requests


class ApiSession:
    def __init__(self):
        self.session = requests.Session()

    def _allure_report(self, method: str, url: str, **kwargs):
        response = self.session.request(method=method, url=url, **kwargs)
        if isinstance(response.request.body, bytes):
            request_body = response.request.body.decode(encoding="utf-8")
        else:
            request_body = response.request.body

        if request_body:
            try:
                # Парсим строку как JSON (преобразует \uXXXX в символы)
                parsed_request_body = json.loads(request_body)
                # Форматируем обратно в строку с кириллицей
                formatted_request_body = json.dumps(parsed_request_body, indent=4,
                                                    ensure_ascii=False)
            except (json.JSONDecodeError, TypeError):
                # Если не JSON или пустой, оставляем как есть
                formatted_request_body = request_body
        else:
            formatted_request_body = request_body

        response_body = {}
        try:
            response_body = response.json()
            response_body_string = json.dumps(response_body, indent=4, ensure_ascii=False)
        except (ValueError, json.JSONDecodeError, TypeError):
            try:
                response_body_string = response.content.decode(encoding="utf-8")
            except (UnicodeDecodeError, AttributeError):
                response_body_string = str(response.content)

        headers_json_request = json.dumps(
            dict(response.request.headers),
            indent=4,
            ensure_ascii=False
        )

        headers_json_response = json.dumps(
            dict(response.headers),
            indent=4,
            ensure_ascii=False
        )

        allure.attach(
            body=f"Request:\n"
                 f"Method: {method}\n"
                 f"URL: {response.request.url}\n"
                 f"Headers: {headers_json_request}\n"
                 f"Body: {formatted_request_body}\n\n"
                 f"Response:\n"
                 f"Status code: {response.status_code}\n"
                 f"Headers: {headers_json_response}\n"
                 f"Body: {response_body_string}\n",
            name="Детальная информация о запросе и ответе",
            attachment_type=allure.attachment_type.TEXT,
        )
        return response

    @allure.step("GET-запрос к адресу {url}")
    def get(
            self,
            url: str,
            params: dict | None = None,
            headers: dict | None = None
    ):
        return self._allure_report("GET", url=url, params=params, headers=headers)

    @allure.step("POST-запрос к адресу {url}")
    def post(
            self,
            url: str,
            params: dict | None = None,
            json: dict | None = None,
            headers: dict | None = None,
    ):
        return self._allure_report("POST", url=url, params=params, json=json, headers=headers)

    @allure.step("PATCH-запрос к адресу {url}")
    def patch(
            self,
            url: str,
            params: dict | None = None,
            json: dict | None = None
    ):
        return self._allure_report("PATCH", url=url, params=params, json=json)

    @allure.step("PUT-запрос к адресу {url}")
    def put(self,
            url: str,
            json: dict | None = None):
        return self._allure_report("PUT", url=url, json=json)
