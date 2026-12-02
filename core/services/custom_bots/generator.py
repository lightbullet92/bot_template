import re
from pathlib import Path
from string import Template
from .models import SOURCES_DIR, TEMPLATES_DIR, PLATFORM_TEMPLATES


def generate_bot_file(
    owner: str,
    platform: str,
    file_slug: str,
    bot_name: str,
    token: str,
    autostart: bool = False,
) -> Path:
    """Создает подпапку пользователя и генерирует .py файл из .py.tpl шаблона."""
    clean_owner = re.sub(r"[^a-zA-Z0-9_-]", "", owner) or "User"
    clean_slug = re.sub(r"[^a-zA-Z0-9_-]", "", file_slug.replace(".py", "")) or "mybot"
    clean_platform = platform if platform in PLATFORM_TEMPLATES else "telegram"

    tpl_path = TEMPLATES_DIR / PLATFORM_TEMPLATES[clean_platform]
    if not tpl_path.exists():
        raise FileNotFoundError(f"Шаблон не найден: {tpl_path}")

    target_dir = SOURCES_DIR / clean_owner / clean_platform
    target_dir.mkdir(parents=True, exist_ok=True)
    target_file = target_dir / f"{clean_slug}.py"

    if target_file.exists():
        raise FileExistsError(f"Файл {target_file} уже существует")

    env_var = f"{clean_owner}_{clean_slug}_TOKEN".upper()
    raw_template = tpl_path.read_text(encoding="utf-8")

    code = Template(raw_template).safe_substitute(
        bot_name=bot_name.replace('"', "'") or clean_slug,
        env_var=env_var,
        token=token.strip(),
        autostart=str(autostart),
    )

    target_file.write_text(code, encoding="utf-8")
    return target_file
