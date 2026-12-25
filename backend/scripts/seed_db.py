"""Cria as tabelas e carrega o catálogo. Pode rodar mais de uma vez.

Uso (dentro de backend/): python -m scripts.seed_db
"""
import json
from pathlib import Path

from app.db import Base, SessionLocal, engine
from app.models import Game

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


def main() -> None:
    if not CATALOG_PATH.exists():
        raise SystemExit("Catálogo não encontrado. Rode antes: python -m scripts.prepare_data")
    with CATALOG_PATH.open(encoding="utf-8") as f:
        games = json.load(f)

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for game in games:
            db.merge(Game(**game))  # insere ou atualiza pelo id
        db.commit()

    print(f"{len(games)} jogos no banco")


if __name__ == "__main__":
    main()
