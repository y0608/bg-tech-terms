"""Validate terms/*.yml and build the static site into dist/.

Fields are listed in fields.yml.

Usage:
    python3 scripts/build.py            # validate + build
    python3 scripts/build.py --check    # validate only
"""
import json
import re
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TERMS_DIR = ROOT / "terms"
SITE_DIR = ROOT / "site"
DIST_DIR = ROOT / "dist"
FIELDS_FILE = ROOT / "fields.yml"


def load_fields():
    try:
        fields = yaml.safe_load(FIELDS_FILE.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        sys.exit(f"✗ fields.yml: невалиден YAML\n  {e}")
    if not is_str_list(fields):
        sys.exit("✗ fields.yml: трябва да е непразен списък от текстове")
    duplicates = sorted({f for f in fields if fields.count(f) > 1})
    if duplicates:
        sys.exit(f"✗ fields.yml: повтарящи се области: {', '.join(duplicates)}")
    return [f.strip() for f in fields]


REQUIRED = {"en", "bg", "field", "sources"}
ALLOWED = REQUIRED | {"en_aliases", "alternatives", "notes"}
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def is_str_list(value):
    return isinstance(value, list) and value and all(isinstance(x, str) and x.strip() for x in value)


def validate(path, data, fields):
    errors = []
    if not isinstance(data, dict):
        return ["файлът трябва да съдържа YAML обект (ключ: стойност)"]

    missing = REQUIRED - data.keys()
    unknown = data.keys() - ALLOWED
    if missing:
        errors.append(f"липсват задължителни полета: {', '.join(sorted(missing))}")
    if unknown:
        errors.append(f"непознати полета: {', '.join(sorted(unknown))}")

    for key in ("en", "bg", "notes"):
        if key in data and not (isinstance(data[key], str) and data[key].strip()):
            errors.append(f"„{key}“ трябва да е непразен текст")
    for key in ("en_aliases", "alternatives"):
        if key in data and not is_str_list(data[key]):
            errors.append(f"„{key}“ трябва да е непразен списък от текстове")

    if "field" in data and data["field"] not in fields:
        errors.append(f"„field“ трябва да е една от: {', '.join(fields)} (вижте fields.yml)")

    sources = data.get("sources")
    if "sources" in data:
        if not isinstance(sources, list) or not sources:
            errors.append("„sources“ трябва да съдържа поне един източник")
        else:
            for i, src in enumerate(sources, 1):
                if not isinstance(src, dict) or not str(src.get("title", "")).strip():
                    errors.append(f"източник {i}: липсва „title“")
                elif not str(src.get("url", "")).startswith(("http://", "https://")):
                    errors.append(f"източник {i}: „url“ трябва да започва с http:// или https://")

    if not SLUG_RE.match(path.stem):
        errors.append("името на файла трябва да е с малки латински букви, цифри и тирета")
    elif isinstance(data.get("en"), str) and path.stem != slugify(data["en"]):
        errors.append(f"името на файла трябва да е {slugify(data['en'])}.yml (според „en“)")

    return errors


def load_terms(fields):
    terms, failed = [], False
    seen = {}
    for path in sorted(TERMS_DIR.glob("*")):
        rel = path.relative_to(ROOT)
        if path.suffix != ".yml":
            print(f"✗ {rel}: разширението трябва да е .yml")
            failed = True
            continue
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            print(f"✗ {rel}: невалиден YAML\n  {e}")
            failed = True
            continue

        errors = validate(path, data, fields)
        key = str(data.get("en", "")).lower() if isinstance(data, dict) else ""
        if key and key in seen:
            errors.append(f"терминът вече съществува в {seen[key]}")
        seen.setdefault(key, rel)

        if errors:
            failed = True
            for err in errors:
                print(f"✗ {rel}: {err}")
        else:
            terms.append({"id": path.stem, **data})
    return terms, failed


def main():
    fields = load_fields()
    terms, failed = load_terms(fields)
    if failed:
        sys.exit("\nВалидирането не мина. Поправете грешките по-горе.")
    print(f"✓ {len(terms)} термина са валидни")
    if "--check" in sys.argv:
        return

    terms.sort(key=lambda t: t["en"].lower())
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    shutil.copytree(SITE_DIR, DIST_DIR)
    payload = {"fields": fields, "terms": terms}
    (DIST_DIR / "terms.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"✓ сайтът е генериран в {DIST_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
