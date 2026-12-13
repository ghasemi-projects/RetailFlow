
from retailflow.database.connection import get_connection
from retailflow.database.schema import create_tables


def test_create_tables(tmp_path):
    database_path = tmp_path / "test_schema.db"

    create_tables(database_path)

    connection = get_connection(database_path)

    try:
        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            """
        ).fetchall()

        table_names = [row["name"] for row in tables]

        assert "products" in table_names
        assert "customers" in table_names
        assert "suppliers" in table_names

    finally:
        connection.close()
