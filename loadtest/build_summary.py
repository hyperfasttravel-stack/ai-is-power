import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SCENARIOS = ["S1_single_1000", "S2_three_200_delay", "S3_five_200_delay"]
USERS = {"S1_single_1000": 1, "S2_three_200_delay": 3, "S3_five_200_delay": 5}


def parse(csv_path: Path) -> dict:
    if not csv_path.exists():
        return {}
    last = None
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if (row.get("Name") or "").strip().lower() == "aggregated":
                last = row
    if not last:
        return {}
    def n(k):
        try:
            return float((last.get(k) or "0").replace(",", "."))
        except Exception:
            return 0.0
    return {
        "requests": int(n("Request Count")),
        "failures": int(n("Failure Count")),
        "rps": n("Requests/s"),
        "avg_ms": n("Average Response Time"),
        "median_ms": n("Median Response Time"),
        "max_ms": n("Max Response Time"),
    }


def main():
    lines = [
        "# Отчёт нагрузочного тестирования AIisPower",
        "",
        "| Сценарий | Users | Requests | Failures | RPS | Avg ms | Median ms | Max ms |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name in SCENARIOS:
        s = parse(BASE / f"{name}_stats.csv")
        def f(v, nd=2):
            return f"{v:.{nd}f}" if isinstance(v, (int, float)) else "—"
        lines.append(
            f"| {name} | {USERS[name]} | {s.get('requests', '—')} | {s.get('failures', '—')} | "
            f"{f(s.get('rps'), 2)} | {f(s.get('avg_ms'), 1)} | {f(s.get('median_ms'), 1)} | {f(s.get('max_ms'), 1)} |"
        )
    out = BASE / "loadtest" / "summary.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("OK:", out)


if __name__ == "__main__":
    main()