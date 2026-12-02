from pathlib import Path
import yaml

class I18n:
    def __init__(self, locales_dir: str = "locales", default_lang: str = "ru"):
        self.locales_dir = Path(locales_dir)
        self.default_lang = default_lang
        self.translations: dict[str, dict] = {}
        self.load()

    def load(self):
        if not self.locales_dir.exists():
            return
        for lang_dir in self.locales_dir.iterdir():
            if lang_dir.is_dir():
                lang = lang_dir.name
                self.translations[lang] = {}
                for file in lang_dir.glob("*.yaml"):
                    with open(file, "r", encoding="utf-8") as f:
                        self.translations[lang][file.stem] = yaml.safe_load(f) or {}

    def get(self, key: str, lang: str = None, **kwargs) -> str:
        lang = lang if lang in self.translations else self.default_lang
        val = self.translations.get(lang, {})
        for part in key.split("."):
            if isinstance(val, dict):
                val = val.get(part)
            else:
                return key
        if isinstance(val, str):
            return val.format(**kwargs) if kwargs else val
        return key

i18n = I18n()
