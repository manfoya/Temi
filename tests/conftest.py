"""Database fixtures. They use their own database, temi_test, never temi."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from temi.core.settings import get_settings

TEST_DB = "temi_test"


@pytest.fixture(scope="session")
def alembic_config():
    owner = make_url(get_settings().migration_database_url)
    admin = create_engine(owner, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)"))
            connection.execute(text(f"CREATE DATABASE {TEST_DB}"))
    except OperationalError as error:
        pytest.fail(f"PostgreSQL is unreachable, start it with compose.yml first.\n{error.orig}")
    config = Config(Path(__file__).parent.parent / "alembic.ini")
    url = owner.set(database=TEST_DB).render_as_string(hide_password=False)
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(config, "head")
    return config


@pytest.fixture
def owner_db(alembic_config):
    """Full rights, to prepare data. Starts empty."""
    engine = create_engine(alembic_config.get_main_option("sqlalchemy.url"))
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE schools, users CASCADE"))
    yield sessionmaker(engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def app_db(owner_db):
    """The rights of the API. One connection, to catch leaks between requests."""
    url = make_url(get_settings().database_url).set(database=TEST_DB)
    engine = create_engine(url, pool_size=1, max_overflow=0)
    yield sessionmaker(engine, expire_on_commit=False)
    engine.dispose()
