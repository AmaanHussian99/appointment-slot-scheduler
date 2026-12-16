import json
from pathlib import Path

LOCALES_DIR = Path(__file__).parent / "locales"
_CACHE: dict[str, dict[str, str]] = {}


def get_message(key: str, lang: str = "en") -> str:
    """Fetch a localized user-facing string with English fallback."""
    lang = lang.lower() if lang else "en"
    if lang not in _CACHE:
        file_path = LOCALES_DIR / f"{lang}.json"
        if not file_path.exists():
            file_path = LOCALES_DIR / "en.json"
        with open(file_path, "r", encoding="utf-8") as f:
            _CACHE[lang] = json.load(f)

    if key in _CACHE[lang]:
        return _CACHE[lang][key]

    if "en" not in _CACHE:
        with open(LOCALES_DIR / "en.json", "r", encoding="utf-8") as f:
            _CACHE["en"] = json.load(f)
    return _CACHE["en"].get(key, key)