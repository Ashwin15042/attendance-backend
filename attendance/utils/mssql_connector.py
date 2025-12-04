import pyodbc
from django.conf import settings

def get_mssql_connection():
    db = settings.DATABASES['mssql_db']
    conn_str = (
        f"DRIVER={{{db['OPTIONS']['driver']}}};"
        f"SERVER={db['HOST']},{db['PORT']};"
        f"DATABASE={db['NAME']};"
        f"UID={db['USER']};"
        f"PWD={db['PASSWORD']};"
    )
    return pyodbc.connect(conn_str)


def fetch_all(query, params=None):
    """Fetch all rows from MSSQL query as list of dicts."""
    with get_mssql_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params or [])
        columns = [col[0] for col in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        return results


def fetch_one(query, params=None):
    """Fetch one row from MSSQL query as dict."""
    with get_mssql_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params or [])
        row = cursor.fetchone()
        if not row:
            return None
        columns = [col[0] for col in cursor.description]
        return dict(zip(columns, row))


def execute_non_query(query, params=None):
    """Run INSERT/UPDATE/DELETE query."""
    with get_mssql_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params or [])
        conn.commit()