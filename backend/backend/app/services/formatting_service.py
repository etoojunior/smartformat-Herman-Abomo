import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def load_rules():
    path = BASE_DIR / "charte" / "academic_rules.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

rules = load_rules()


def get_font():
    return rules["formatting"]["font"]


def get_margins():
    return rules["formatting"]["margins"]


def get_paragraph():
    return rules["formatting"]["paragraph"]


def get_pagination():
    return rules["pagination"]


def get_headings():
    return rules["headings"]


def get_cover_page():
    return rules["cover_page"]