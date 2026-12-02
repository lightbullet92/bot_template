from pathlib import Path
from typing import Any

ENV_PATH = Path(".env")

def _format_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    val_str = str(value)
    # Если в значении есть пробелы или спецсимволы (например, #), оборачиваем в кавычки
    if any(c in val_str for c in (" ", "#", "'", '"')):
        return f'"{val_str}"'
    return val_str

def update_env(updates: dict[str, Any]) -> None:
    """Обновляет переданные ключи в .env файле, сохраняя структуру и комментарии."""
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines() if ENV_PATH.exists() else []
    
    # Приводим ключи к верхнему регистру, как принято в .env
    formatted_updates = {k.upper(): _format_value(v) for k, v in updates.items()}
    updated_keys = set()
    new_lines = []

    for line in lines:
        stripped = line.strip()
        # Пропускаем пустые строки и комментарии
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            new_lines.append(line)
            continue

        key, _ = stripped.split("=", 1)
        key_clean = key.strip().upper()

        if key_clean in formatted_updates:
            new_lines.append(f"{key_clean}={formatted_updates[key_clean]}")
            updated_keys.add(key_clean)
        else:
            new_lines.append(line)

    # Добавляем ключи, которых раньше не было в файле
    for key, val in formatted_updates.items():
        if key not in updated_keys:
            new_lines.append(f"{key}={val}")

    ENV_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
