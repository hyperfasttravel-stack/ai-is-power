import csv
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPORTS_DIR = BASE_DIR / "reports"
# папка reports уже создана вручную — ничего не делаем

HOST = os.getenv("TARGET_HOST", "http://127.0.0.1:8000")
MODE = os.getenv("LOCUST_MODE", "mock")

SCENARIOS = [
    {
        "name": "S1_single_1000",
        "users": 1,
        "spawn_rate": 1,
        "duration": "5m",     # 1 пользователь, 0 задержки → ~1000 запросов
        "wait_min": 0,
        "wait_max": 0,
    },
    {
        "name": "S2_three_200_delay",
        "users": 3,
        "spawn_rate": 1,
        "duration": "3m",
        "wait_min": 0.1,
        "wait_max": 0.5,
    },
    {
        "name": "S3_five_200_delay",
        "users": 5,
        "spawn_rate": 1,
        "duration": "3m",
        "wait_min": 0.1,
        "wait_max": 0.5,
    },
]


def run_locust(sc: dict) -> Path:
    prefix = Path(sc["name"])          # CSV в текущую директорию (ai-is-power)
    env = os.environ.copy()
    env["LOCUST_MODE"] = MODE
    env["LOCUST_WAIT_MIN"] = str(sc["wait_min"])
    env["LOCUST_WAIT_MAX"] = str(sc["wait_max"])

    cmd = [
        sys.executable, "-m", "locust",
        "-f", str(BASE_DIR / "locustfile.py"),
        "--headless",
        "--host", HOST,
        "-u", str(sc["users"]),
        "-r", str(sc["spawn_rate"]),
        "-t", sc["duration"],
        "--csv", sc["name"],
        "--only-summary",
        "--stop-timeout", "10",
    ]
    print(f"\n=== Запуск сценария {sc['name']} ===")
    print("CMD:", " ".join(cmd))
    subprocess.run(cmd, env=env, check=True)
    return prefix
    return REPORTS_DIR / sc["name"]


def parse_stats(csv_path: Path) -> dict:
    """Читает <prefix>_stats.csv и вытаскивает агрегат 'Aggregated' (устойчиво к пробелам)."""
    if not csv_path.exists():
        return {}
    with csv_path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = (row.get("Name") or "").strip().lower()
            if name == "aggregated":
                def _num(key):
                    try:
                        return float((row.get(key) or "0").replace(",", "."))
                    except Exception:
                        return 0.0
                return {
                    "requests": int(_num("Request Count")),
                    "failures": int(_num("Failure Count")),
                    "median_ms": _num("Median Response Time"),
                    "avg_ms": _num("Average Response Time"),
                    "min_ms": _num("Min Response Time"),
                    "max_ms": _num("Max Response Time"),
                    "rps": _num("Requests/s"),
                }
    return {}


def write_summary(results: list[dict]) -> Path:
    md_path = REPORTS_DIR / "summary.md"
    lines = [
        f"# Отчёт нагрузочного тестирования AIisPower",
        f"",
        f"*Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}*",
        f"*Режим: {MODE}*",
        f"*Хост: {HOST}*",
        f"",
        "| Сценарий | Пользователи | Запросов | Ошибок | RPS | Avg, мс | Median, мс | Max, мс |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        s = r["stats"]
        def _fmt(v, nd=2):
            return f"{v:.{nd}f}" if isinstance(v, (int, float)) else "—"
        lines.append(
            f"| {r['name']} | {r['users']} | {s.get('requests', '—')} | "
            f"{s.get('failures', '—')} | {_fmt(s.get('rps'), 2)} | "
            f"{_fmt(s.get('avg_ms'), 1)} | {_fmt(s.get('median_ms'), 1)} | "
            f"{_fmt(s.get('max_ms'), 1)} |"
        ) 
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nСводка: {md_path}")
    return md_path


def main():
    results = []
    for sc in SCENARIOS:
        prefix = run_locust(sc)
        stats_path = prefix.with_name(prefix.name + "_stats.csv")
        stats = parse_stats(stats_path)
        results.append({"name": sc["name"], "users": sc["users"], "stats": stats})
        time.sleep(2)
    write_summary(results)
    print("Готово.")


if __name__ == "__main__":
    main()