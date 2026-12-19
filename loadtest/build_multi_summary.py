import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PREFIXES = ["W1_fast", "W2_medium", "W3_slow", "W4_mid", "W5_slower"]  # добавь W4, W5 если запускал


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
        "# Многопроцессный нагрузочный тест AIisPower",
        "",
        "| Окно / клиент | Requests | Failures | RPS | Avg ms | Median ms | Max ms |",
        "|---|---|---|---|---|---|---|",
    ]
    total_req = 0
    total_fail = 0
    for p in PREFIXES:
        s = parse(BASE / f"{p}_stats.csv")
        total_req += s.get("requests", 0)
        total_fail += s.get("failures", 0)
        def f(v, nd=2):
            return f"{v:.{nd}f}" if isinstance(v, (int, float)) else "—"
        lines.append(
            f"| {p} | {s.get('requests', '—')} | {s.get('failures', '—')} | "
            f"{f(s.get('rps'))} | {f(s.get('avg_ms'), 1)} | {f(s.get('median_ms'), 1)} | {f(s.get('max_ms'), 1)} |"
        )
        # Суммарный RPS = сумма RPS всех клиентов.
    # Avg/Median/Max — взвешенное среднее по числу запросов (чтобы крупные окна влияли сильнее).
    sum_rps = 0.0
    weighted = {"avg_ms": 0.0, "median_ms": 0.0, "max_ms": 0.0}
    w_sum = 0
    for p in PREFIXES:
        s = parse(BASE / f"{p}_stats.csv")
        req = s.get("requests", 0)
        if req <= 0:
            continue
        sum_rps += s.get("rps", 0.0)
        w_sum += req
        for k in weighted:
            weighted[k] += s.get(k, 0.0) * req
    if w_sum > 0:
        avg_w = weighted["avg_ms"] / w_sum
        med_w = weighted["median_ms"] / w_sum
        max_w = weighted["max_ms"] / w_sum
    else:
        avg_w = med_w = max_w = 0.0
    lines.append(
        f"| **Итого** | **{total_req}** | **{total_fail}** | **{sum_rps:.2f}** | "
        f"**{avg_w:.1f}** | **{med_w:.1f}** | **{max_w:.1f}** |"
    )
    out = BASE / "loadtest" / "multi_summary.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("OK:", out)


if __name__ == "__main__":
    main()