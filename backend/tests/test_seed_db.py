from sqlalchemy import select

from app.db import SessionLocal
from app.models import Game, Review, User
from scripts.seed_db import sync


def test_sincroniza_sem_apagar_reviews(empty_db, games):
    catalog = [{**g, "year": 2020, "description": "", "image_url": "", "negative": 0}
               for g in games]
    with SessionLocal() as db:
        assert sync(db, catalog) == (0, 0)
        user = User(username="gui", password_hash="x")
        db.add(user)
        db.flush()
        db.add(Review(user_id=user.id, game_id=1, rating=5))
        db.commit()

        # Os jogos 1 (com review) e 2 (sem) saem do catálogo; o 3 muda de nome.
        rest = [{**catalog[2], "name": "Novo nome"}, *catalog[3:]]
        assert sync(db, rest) == (1, 1)
        assert set(db.scalars(select(Game.id))) == {1, 3, 4, 5, 6}
        assert db.get(Game, 3).name == "Novo nome"
        assert db.scalar(select(Review.rating)) == 5
