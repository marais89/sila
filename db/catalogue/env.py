"""Run Alembic exclusively on the caller's open test transaction."""

from alembic import context

connection = context.config.attributes["connection"]
context.configure(
    connection=connection, version_table_schema=connection.info["pilot_schema"]
)
with context.begin_transaction():
    context.run_migrations()
