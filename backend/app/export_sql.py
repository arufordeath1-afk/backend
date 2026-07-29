"""
Exports the current SQLite schema + seeded data as plain Postgres-compatible
SQL: CREATE TABLE statements (compiled for the postgresql dialect) followed
by INSERT statements for every row. Also stamps alembic_version so the CLI
tool doesn't try to re-run the initial migration later.

This lets someone deploy without touching a terminal at all: paste the
output into Neon's web-based SQL Editor.

Run with:  python -m app.export_sql > seed.sql
"""
import sys
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable
from sqlalchemy import text

from app.database import Base, engine
from app import models

ALEMBIC_REVISION = "13f254b9f2c0"

TABLE_ORDER = [
    models.Region, models.Division, models.Office, models.Product,
    models.User, models.Customer, models.Revenue,
    models.UploadBatch, models.AuditLog,
]


def sql_literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    # strings / datetimes -> quoted, escape single quotes
    s = str(value).replace("'", "''")
    return f"'{s}'"


def main():
    out = []
    out.append("-- Auto-generated schema + seed data for the India Post Karnataka")
    out.append("-- Circle Revenue Intelligence backend. Paste this whole file into")
    out.append("-- Neon's SQL Editor (or any Postgres GUI client) and run it once.")
    out.append("BEGIN;")
    out.append("")

    # Schema
    for model in TABLE_ORDER:
        ddl = str(CreateTable(model.__table__).compile(dialect=postgresql.dialect())).strip()
        out.append(ddl + ";")
        out.append("")

    # alembic bookkeeping so the CLI tool recognizes this as already-migrated
    out.append("CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL);")
    out.append(f"INSERT INTO alembic_version (version_num) VALUES ('{ALEMBIC_REVISION}');")
    out.append("")

    # Data
    with engine.connect() as conn:
        for model in TABLE_ORDER:
            table = model.__table__
            rows = conn.execute(table.select()).mappings().all()
            if not rows:
                continue
            cols = list(rows[0].keys())
            out.append(f"-- {len(rows)} rows for {table.name}")
            for row in rows:
                values = ", ".join(sql_literal(row[c]) for c in cols)
                col_list = ", ".join(f'"{c}"' for c in cols)
                out.append(f'INSERT INTO "{table.name}" ({col_list}) VALUES ({values});')
            out.append("")

    # Fix Postgres sequences to continue after the manually-inserted IDs
    for model in TABLE_ORDER:
        table = model.__table__
        pk_cols = [c.name for c in table.primary_key.columns]
        if len(pk_cols) == 1 and table.columns[pk_cols[0]].autoincrement:
            pk = pk_cols[0]
            out.append(
                f"SELECT setval(pg_get_serial_sequence('{table.name}', '{pk}'), "
                f"COALESCE((SELECT MAX({pk}) FROM \"{table.name}\"), 1), true);"
            )

    out.append("")
    out.append("COMMIT;")
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
