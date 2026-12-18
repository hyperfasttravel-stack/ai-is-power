import ast
import re


def detect_language(code: str) -> str:
    sample = code.strip()
    if any(k in sample for k in ("def ", "import ", "from ", "async def ", "elif ", "self.")):
        return "python"
    if any(k in sample for k in ("<html", "<div", "<script", "<!DOCTYPE")):
        return "html"
    return "javascript"


def minify_code(code: str, lang: str = "python") -> str:
    if not code.strip():
        return ""
    lines = code.splitlines()
    cleaned: list[str] = []

    if lang == "python":
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            no_inline = re.sub(r"\s+#[^'\"]*$", "", line)
            if no_inline.strip():
                cleaned.append(no_inline.rstrip())
    else:
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("//"):
                continue
            cleaned.append(line.rstrip())

    return "\n".join(cleaned)


def build_python_skeleton(code: str, keep_function: str | None = None) -> str:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return minify_code(code, "python")

    lines = code.splitlines()
    collapse_ranges: list[tuple[int, int, str]] = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if keep_function and node.name == keep_function.strip():
                continue
            if node.body and hasattr(node, "end_lineno") and node.end_lineno:
                first_body_line = node.body[0].lineno
                last_body_line = node.end_lineno
                hidden_count = last_body_line - first_body_line + 1
                if hidden_count >= 3:
                    indent = " " * (node.col_offset + 4)
                    collapse_ranges.append(
                        (first_body_line, last_body_line, f"{indent}... # [скрыто {hidden_count} строк кода]")
                    )

    collapse_ranges.sort(key=lambda x: x[0])
    filtered_ranges: list[tuple[int, int, str]] = []
    for start, end, placeholder in collapse_ranges:
        if filtered_ranges and start <= filtered_ranges[-1][1]:
            continue
        filtered_ranges.append((start, end, placeholder))

    result_lines: list[str] = []
    idx = 1
    total = len(lines)
    range_ptr = 0

    while idx <= total:
        if range_ptr < len(filtered_ranges) and idx == filtered_ranges[range_ptr][0]:
            start, end, placeholder = filtered_ranges[range_ptr]
            result_lines.append(placeholder)
            idx = end + 1
            range_ptr += 1
        else:
            line = lines[idx - 1]
            if line.strip() and not line.strip().startswith("#"):
                result_lines.append(line.rstrip())
            idx += 1

    return "\n".join(result_lines)


def optimize_prompt(
    task: str,
    code: str = "",
    lang: str = "auto",
    mode: str = "minify",
    ui_level: str = "new",
    keep_function: str | None = None,
) -> dict:
    if lang == "auto" and code.strip():
        lang = detect_language(code)
    processed_code = ""

    if code.strip():
        if mode == "skeleton" and lang == "python":
            processed_code = build_python_skeleton(code, keep_function)
        else:
            processed_code = minify_code(code, lang)

    if ui_level == "pro":
        sys_rules = (
            "[ИНСТРУКЦИЯ: РЕЖИМ PRO]\n"
            "Дай точный, технически грамотный и развёрнутый ответ по задаче или коду. "
            "Укажи суть решения, разбор логики или готовый исправленный код. Не отвечай одним словом."
        )
    else:
        sys_rules = (
            "[ИНСТРУКЦИЯ: РЕЖИМ ДЛЯ НОВИЧКА]\n"
            "Объясни решение понятным, дружелюбным языком по шагам. "
            "Если есть код — подробно поясни, что он делает и как его применить. Не отвечай одним словом."
        )

    parts = [sys_rules, f"\n[ЗАДАЧА]\n{task.strip()}"]
    if processed_code:
        parts.append(f"\n[КОНТЕКСТ КОДА ({lang.upper()}, режим: {mode})]\n```{lang}\n{processed_code}\n```")

    final_prompt = "\n".join(parts)
    compressed_code_len = len(processed_code)
    raw_code_len = len(code)
    saved_chars = max(0, raw_code_len - compressed_code_len)
    saved_pct = round((saved_chars / raw_code_len) * 100) if raw_code_len > 0 else 0

    return {
        "final_prompt": final_prompt,
        "processed_code": processed_code,
        "raw_code_chars": raw_code_len,
        "compressed_code_chars": compressed_code_len,
        "saved_chars": saved_chars,
        "saved_percent": saved_pct,
        "total_prompt_chars": len(final_prompt),
    }
