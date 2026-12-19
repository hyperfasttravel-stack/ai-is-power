# ⚡ AIisPower — AI-роутер, трекер квот и AST-оптимизатор контекста

Локальная рабочая среда для разработчиков, использующих LLM: единый хаб нейросетей с разделением по доступности (РФ без ВПН / с ВПН), трекером лимитов и таймерами сброса, синтаксическим сжатием кода через # AIisPower

Умный роутер ИИ, трекер квот и оптимизация токенов для разработки из РФ.

## Стек
- Python 3.12+ / FastAPI / SQLite
- Frontend: vanilla HTML/CSS/JS (`web/index.html`)
- Тесты: pytest + Playwright

## Нагрузочное тестирование

См. [`loadtest/README.md`](loadtest/README.md).

Кратко:
- **1 процесс Locust, 1 пользователь:** ~30 300 запросов / 5 мин, **~101 RPS**, 0 ошибок.
- **5 независимых клиентов:** **~108 RPS** суммарно, 0 ошибок.
- **Latency:** avg 9.7–11.2 мс, median 9–10 мс.

### Сценарий 1 — один процесс

| Сценарий | Users | Requests | Failures | RPS | Avg ms | Median ms | Max ms |
|---|---|---|---|---|---|---|---|
| S1_single_1000 | 1 | 30342 | 0 | 101.23 | 9.7 | 9.0 | 781.6 |
| S2_three_200_delay | 3 | 1720 | 0 | 9.58 | 10.6 | 9.0 | 75.0 |
| S3_five_200_delay | 5 | 2788 | 0 | 15.53 | 10.9 | 10.0 | 44.3 |

### Сценарий 2 — пять независимых процессов

| Окно / клиент | Requests | Failures | RPS | Avg ms | Median ms | Max ms |
|---|---|---|---|---|---|---|
| W1_fast | 18277 | 0 | 101.75 | 9.7 | 9.0 | 678.3 |
| W2_medium | 492 | 0 | 2.74 | 11.2 | 10.0 | 75.2 |
| W3_slow | 154 | 0 | 0.86 | 10.8 | 10.0 | 29.6 |
| W4_mid | 348 | 0 | 1.94 | 11.1 | 10.0 | 104.5 |
| W5_slower | 116 | 0 | 0.65 | 11.2 | 10.0 | 35.3 |
| **Итого** | **19387** | **0** | **107.94** | **9.8** | **9.1** | **655.3** |

## 📸 Скриншоты интерфейса

<p align="center">
  <img src="screenshots/1.PNG" width="250" />
  <img src="screenshots/2.PNG" width="250" />
  <img src="screenshots/3.PNG" width="250" />
  <img src="screenshots/4.PNG" width="250" />
</p>

## Запуск
```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --reload

Откройте `http://127.0.0.1:8000` в браузере.

### Запуск в Docker
```bash
docker build -t ai-is-power .
docker run -p 8000:8000 ai-is-power
```
