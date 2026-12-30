from alembic import command


def test_models_and_migrations_agree(alembic_config):
    command.check(alembic_config)


def test_migrations_can_be_undone(alembic_config):
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
