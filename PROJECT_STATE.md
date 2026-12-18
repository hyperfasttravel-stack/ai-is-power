# PROJECT_STATE — AIisPower

*Обновлено: 18.12.2026*

## 1. Суть и стек проекта
AIisPower — веб-роутер ИИ и трекер квот для разработки из РФ.
Стек: Python 3.12+ / FastAPI / SQLite / vanilla HTML+JS (`web/index.html`).
Тесты: pytest + Playwright (`tests/test_core.py`, `tests/test_providers_live.py`, `tests/test_ui.py`).

## 2. Что уже реализовано
- [x] Хаб моделей (РФ / ВПН), карточки с квотами, countdown сброса
- [x] Мульти-чат: выбор провайдера, API-ключ, модель, ветки диалога, сжатие кода (minify / AST-skeleton)
- [x] Аутентификация (SQLite users), тарифы FREE/PRO, прокси-роутер (PRO)
- [x] Ветки: создание / переключение / удаление, авто-создание `main` при новом проекте
- [x] Генератор `PROJECT_STATE.md` (ручной + через ИИ по истории)
- [x] Автотесты: core (API), providers_live (живые провайдеры), UI (Playwright)
- [x] Яндекс Cloud AI работает из РФ без прокси (ключ `folder_id:secret`)
- [x] GitHub Models удалён из `PROVIDERS` (закрыт 30.07.2026)

## 3. Где остановились и следующий шаг
Текущее состояние тестов: **16 passed, 3 skipped, 1 failed** (`test_01_hub_all_icons_and_buttons`).
Причина падения: подсказки `.help-q` открываются по hover (`onmouseenter`/`onmouseleave`), а тест кликает по всем и ждёт, что все `.tip-box` будут открыты одновременно (`assert count == total_q`).

Следующий шаг (на выбор):
1. Переделать `.help-q` на `onclick="...toggle('open')"` в `web/index.html` (в `renderCard` и двух кнопках в мульти-чате) — тогда тест пройдёт и UX станет лучше.
2. Либо ослабить тест: проверять `>= 1` вместо `== total_q`.

## 4. Обнаруженные ошибки и нюансы
- Gemini / Groq / OpenRouter требуют рабочий прокси (блок по региону РФ).
- NekoRay: порт `127.0.0.1:2080` слушается, но выбранный VLESS-профиль не пропускает TLS (`failed to receive handshake`). Нужен профиль со статусом «Доступен».
- Яндекс: ключ в формате `folder_id:secret` (`b1g...:AQVN...`), работает напрямую.
- GitHub Models закрыт 30.07.2026 — удалён из `PROVIDERS`.
- В `llm_gateway.py` для Яндекса стоит `trust_env=False`, чтобы не подхватывать системный прокси из окружения.
- Кнопка `🧹` рядом с «Проект» — очистка сообщений ветки (`clearChatHistory`), кнопка `×` рядом с селектом веток — удаление ветки (`deleteCurrentBranch`).
- Qwen (DashScope / QwenCloud) требует привязки карты — отложено, не добавляем.

## 5. Быстрый запуск
```bash
python -m uvicorn app.main:app --reload