"""Tests verifying Alembic migrations and idempotent demo seeding."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.seed.demo_data import seed_demo_data


def test_alembic_upgrade_downgrade_and_seed_idempotency(tmp_path: Path) -> None:
    db_path = tmp_path / "alembic_test.db"
    db_url = f"sqlite:///{db_path}"

    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    # Prevent alembic/env.py from overwriting sqlalchemy.url via Settings if env differs
    import os

    old_db_url = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = db_url
    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        command.upgrade(alembic_cfg, "head")

        engine = create_engine(db_url, connect_args={"check_same_thread": False})
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert {"properties", "leads", "conversations", "messages", "appointments"}.issubset(tables)

        SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
        with SessionLocal() as db:
            first_counts = seed_demo_data(db)
            second_counts = seed_demo_data(db)
            assert first_counts == second_counts
            assert first_counts["properties"] == 10
            assert first_counts["leads"] == 6

        engine.dispose()
        command.downgrade(alembic_cfg, "base")

        engine2 = create_engine(db_url, connect_args={"check_same_thread": False})
        assert "properties" not in set(inspect(engine2).get_table_names())
        engine2.dispose()
    finally:
        if old_db_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = old_db_url
        get_settings.cache_clear()
