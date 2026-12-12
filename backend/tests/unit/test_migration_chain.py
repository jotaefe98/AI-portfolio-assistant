"""The migration chain is a single straight line: no branches, no gaps."""

from alembic.script import ScriptDirectory

from portfolio.migrate import alembic_config


def test_migrations_form_a_single_chain() -> None:
    scripts = ScriptDirectory.from_config(alembic_config(database_url="unused"))
    assert len(scripts.get_heads()) == 1, "two migrations share the same parent"
    revisions = [script.revision for script in scripts.walk_revisions()]
    assert revisions == sorted(revisions, reverse=True), "revision ids are out of order"
