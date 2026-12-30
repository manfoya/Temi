from alembic import context
from sqlalchemy import create_engine

from temi.core.db import Base
from temi.core.settings import get_settings
from temi.identity import models  # noqa: F401  (registers the tables)

url = context.config.get_main_option("sqlalchemy.url") or get_settings().migration_database_url

with create_engine(url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
