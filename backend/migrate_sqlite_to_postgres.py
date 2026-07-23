import os
import sqlite3
from pathlib import Path
from urllib.parse import urlparse
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

# ==========================================================
# MIGRATION TEMPORAIRE SQLITE -> POSTGRESQL POUR SMARTFORMAT
# ==========================================================
load_dotenv()

SQLITE_DB_PATH = Path("smartformat.db")

POSTGRES_URL = os.getenv("DATABASE_URL", "")

TABLES = [
    "users",
    "documents",
    "notifications",
    "activity_logs",
]

CLEAN_POSTGRES_BEFORE_IMPORT = True


def normalize_postgres_url(url: str) -> str:
    if not url:
        raise RuntimeError("DATABASE_URL est absent du fichier .env")
    if url.startswith("postgresql+psycopg2://"):
        return url.replace("postgresql+psycopg2://", "postgresql://", 1)
    if url.startswith("postgresql://"):
        return url
    raise RuntimeError(
        "DATABASE_URL ne pointe pas vers PostgreSQL. "
        "Modifiez temporairement .env avant de lancer ce script."
    )


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def sqlite_table_exists(sqlite_conn, table: str) -> bool:
    cur = sqlite_conn.cursor()
    cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    )
    return cur.fetchone() is not None


def postgres_table_exists(pg_conn, table: str) -> bool:
    with pg_conn.cursor() as cur:
        cur.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_name = %s
            )
            """,
            (table,),
        )
        return cur.fetchone()[0]


def get_sqlite_columns(sqlite_conn, table: str):
    cur = sqlite_conn.cursor()
    cur.execute(f"PRAGMA table_info({quote_identifier(table)})")
    return [row[1] for row in cur.fetchall()]


def get_postgres_columns(pg_conn, table: str):
    with pg_conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
            AND table_name = %s
            ORDER BY ordinal_position
            """,
            (table,),
        )
        return [row[0] for row in cur.fetchall()]


def get_postgres_boolean_columns(pg_conn, table: str):
    with pg_conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
            AND table_name = %s
            AND data_type = 'boolean'
            """,
            (table,),
        )
        return {row[0] for row in cur.fetchall()}


def clean_postgres_tables(pg_conn):
    existing = [table for table in TABLES if postgres_table_exists(pg_conn, table)]
    if not existing:
        print("Aucune table PostgreSQL a nettoyer.")
        return
    tables_sql = ", ".join(quote_identifier(table) for table in reversed(existing))
    with pg_conn.cursor() as cur:
        cur.execute(f"TRUNCATE TABLE {tables_sql} RESTART IDENTITY CASCADE")
    print("Tables PostgreSQL videes avant migration.")


def normalize_value(value, column, boolean_columns):
    if value is None:
        return None
    if column in boolean_columns:
        if isinstance(value, bool):
            return value
        if isinstance(value, int):
            return bool(value)
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "t", "yes", "y", "oui"}
    return value


def reset_sequence(pg_conn, table: str):
    if "id" not in get_postgres_columns(pg_conn, table):
        return
    with pg_conn.cursor() as cur:
        cur.execute("SELECT pg_get_serial_sequence(%s, 'id')", (f"public.{table}",))
        result = cur.fetchone()
        sequence_name = result[0] if result else None
        if not sequence_name:
            return
        cur.execute(f"SELECT COALESCE(MAX(id), 1) FROM {quote_identifier(table)}")
        max_id = cur.fetchone()[0]
        cur.execute("SELECT setval(%s, %s, true)", (sequence_name, max_id))


def migrate_table(sqlite_conn, pg_conn, table: str):
    if not sqlite_table_exists(sqlite_conn, table):
        print(f"[IGNORE] Table absente dans SQLite : {table}")
        return
    if not postgres_table_exists(pg_conn, table):
        print(f"[IGNORE] Table absente dans PostgreSQL : {table}")
        return

    sqlite_columns = get_sqlite_columns(sqlite_conn, table)
    postgres_columns = get_postgres_columns(pg_conn, table)
    common_columns = [col for col in sqlite_columns if col in postgres_columns]

    if not common_columns:
        print(f"[IGNORE] Aucune colonne commune pour : {table}")
        return

    sqlite_cols_sql = ", ".join(quote_identifier(col) for col in common_columns)
    cur_sqlite = sqlite_conn.cursor()
    cur_sqlite.execute(f"SELECT {sqlite_cols_sql} FROM {quote_identifier(table)}")
    rows = cur_sqlite.fetchall()

    if not rows:
        print(f"[OK] {table} : aucune ligne a migrer")
        return

    boolean_columns = get_postgres_boolean_columns(pg_conn, table)
    normalized_rows = []
    for row in rows:
        normalized_rows.append(
            tuple(
                normalize_value(value, col, boolean_columns)
                for value, col in zip(row, common_columns)
            )
        )

    pg_cols_sql = ", ".join(quote_identifier(col) for col in common_columns)
    insert_sql = (
        f"INSERT INTO {quote_identifier(table)} ({pg_cols_sql}) VALUES %s "
        f"ON CONFLICT DO NOTHING"
    )

    with pg_conn.cursor() as cur_pg:
        execute_values(cur_pg, insert_sql, normalized_rows)

    reset_sequence(pg_conn, table)
    print(f"[OK] {table} : {len(normalized_rows)} ligne(s) migree(s)")


def main():
    if not SQLITE_DB_PATH.exists():
        raise FileNotFoundError(
            f"Base SQLite introuvable : {SQLITE_DB_PATH.resolve()}\n"
            "Modifiez SQLITE_DB_PATH dans le script."
        )

    pg_url = normalize_postgres_url(POSTGRES_URL)

    sqlite_conn = sqlite3.connect(SQLITE_DB_PATH)
    pg_conn = psycopg2.connect(pg_url)

    try:
        if CLEAN_POSTGRES_BEFORE_IMPORT:
            clean_postgres_tables(pg_conn)

        for table in TABLES:
            migrate_table(sqlite_conn, pg_conn, table)

        pg_conn.commit()
        print("\nMigration terminee avec succes.")
        print("Vous pouvez maintenant ouvrir pgAdmin et faire les captures.")

    except Exception as exc:
        pg_conn.rollback()
        print("\nERREUR : migration annulee.")
        print(exc)
        raise
    finally:
        sqlite_conn.close()
        pg_conn.close()


if __name__ == "__main__":
    main()