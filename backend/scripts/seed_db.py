"""Cria as tabelas e deixa os jogos do banco iguais ao catálogo. Pode rodar mais de uma vez.

Uso (dentro de backend/): python -m scripts.seed_db
"""
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, engine
from app.models import Game, Review

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


def sync(db: Session, games: list[dict]) -> tuple[int, int]:
    """Insere, atualiza e remove jogos. Devolve quantos saíram e quantos ficaram por ter review."""
    for game in games:
        db.merge(Game(**game))  # insere ou atualiza pelo id

    ids = {game["id"] for game in games}
    reviewed = set(db.scalars(select(Review.game_id).distinct()))
    outdated = [game for game in db.scalars(select(Game)) if game.id not in ids]
    # Apagar um jogo apaga as reviews dele: os avaliados continuam no banco.
    removable = [game for game in outdated if game.id not in reviewed]
    for game in removable:
        db.delete(game)
    db.commit()
    return len(removable), len(outdated) - len(removable)


def main() -> None:
    if not CATALOG_PATH.exists():
        raise SystemExit("Catálogo não encontrado. Rode antes: python -m scripts.prepare_data")
    with CATALOG_PATH.open(encoding="utf-8") as f:
        games = json.load(f)

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        removed, kept = sync(db, games)

    print(f"{len(games)} jogos do catálogo no banco")
    if removed:
        print(f"{removed} jogos fora do catálogo foram removidos")
    if kept:
        print(f"{kept} jogos fora do catálogo foram mantidos porque têm reviews")


if __name__ == "__main__":
    main()
