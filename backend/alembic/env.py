from logging.config import fileConfig
from sqlalchemy import engine_from_config
from alembic import context

this is the Alembic Config object, which provides
access to the values within the .ini file in use.
config = context.config

# Interpret the config file for logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add model's MetaData object here for "autogenerate" support
target_metadata = None

# other values from the config, defined by the needs of env.py,
# may need to be overridden here
def run_migrations_offline():
    """Run migrations in "offline" mode.
    This is used to generate the migration script without
    connecting to a database.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.run_migrations_offline()

def run_migrations_online():
    """Run migrations in "online" mode.
    This is used to run migrations against a database.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata
        )
        context.run_migrations()