import os
import random
from locust import HttpUser, task, between

MODE = os.getenv("LOCUST_MODE", "mock")          # mock | live
WAIT_MIN = float(os.getenv("LOCUST_WAIT_MIN", "0"))
WAIT_MAX = float(os.getenv("LOCUST_WAIT_MAX", "0"))

SAMPLE_CODE = (
    "# Комментарий\n"
    "def unused_helper(x):\n"
    "    temp = x * 100\n"
    "    return temp\n\n"
    "def calc_discount(price):\n"
    "    return price * 0.85\n"
)

PROMPTS = [
    "Объясни, что делает функция calc_discount",
    "Найди ошибку в коде и исправь",
    "Оптимизируй функцию calc_discount",
    "Добавь docstring к функции",
    "Что вернёт calc_discount(100)?",
]


class AIisPowerUser(HttpUser):
    # wait_time задаётся динамически через переменные окружения
    if WAIT_MAX > 0:
        wait_time = between(WAIT_MIN, WAIT_MAX)
    else:
        wait_time = lambda self: 0

    def on_start(self):
        # уникальный проект, чтобы тестовые записи легко было потом удалить
        self.project_name = f"LoadTest_{self.environment.runner.user_count}"

    @task
    def send_message(self):
        endpoint = "/api/chat/send" if MODE == "live" else "/api/chat/send-mock"
        payload = {
            "project_name": self.project_name,
            "branch_id": 1,
            "provider": "yandex" if MODE == "live" else "mock",
            "model": "yandexgpt-lite/latest" if MODE == "live" else "mock",
            "message": random.choice(PROMPTS),
            "code": SAMPLE_CODE,
            "lang": "python",
            "compress_mode": "skeleton",
            "ui_level": "pro",
            "user_email": None,
        }
        with self.client.post(endpoint, json=payload, catch_response=True, name=endpoint) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}: {resp.text[:200]}")
            else:
                try:
                    data = resp.json()
                    if not data.get("reply"):
                        resp.failure("empty reply")
                except Exception as e:
                    resp.failure(f"invalid json: {e}")