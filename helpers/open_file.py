from pathlib import Path

import yaml


def load_sql_file(filename: str) -> str:
    path = Path(__file__).parent.parent / "data" / filename
    with path.open(mode='r', encoding='utf-8') as file:
        return file.read()


def load_yaml_file(filename: str) -> dict:
    path = Path(__file__).parent.parent / "schemas" / filename
    if path:
        with path.open(mode='r', encoding='utf-8') as file:
            return yaml.safe_load(file)
    else:
        return "no file"
