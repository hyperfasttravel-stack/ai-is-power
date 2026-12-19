# ⚡ AIisPower — AI-роутер, трекер квот и AST-оптимизатор контекста

Локальная рабочая среда для разработчиков, использующих LLM: единый хаб нейросетей с разделением по доступности (РФ без ВПН / с ВПН), трекером лимитов и таймерами сброса, синтаксическим сжатием кода через # AIisPower

Умный роутер ИИ, трекер квот и оптимизация токенов для разработки из РФ.

## Стек
- Python 3.12+ / FastAPI / SQLite
- Frontend: vanilla HTML/CSS/JS (`web/index.html`)
- Тесты: pytest + Playwright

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
