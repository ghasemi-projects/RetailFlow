from retailflow.database.connection import get_connection
from retailflow.database.schema import create_tables


def test_create_tables():
    create_tables()

    connection = get_connection()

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