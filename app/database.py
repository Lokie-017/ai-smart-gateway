
import sqlite3

DB_NAME = "gateway.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    # Create table with all required columns
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS request_logs (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            prompt TEXT,
            response TEXT,

            model TEXT,
            provider TEXT,

            input_tokens INTEGER DEFAULT 0,
            output_tokens INTEGER DEFAULT 0,

            latency REAL DEFAULT 0,
            cost REAL DEFAULT 0,

            complexity TEXT,
            route_reason TEXT,

            success BOOLEAN DEFAULT FALSE,
            error TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Check existing database columns
    cursor.execute("PRAGMA table_info(request_logs)")

    columns = [
        row[1] for row in cursor.fetchall()
    ]

    # Migrate older database safely
    required_columns = {
        "provider": "TEXT",
        "complexity": "TEXT",
        "route_reason": "TEXT",
        "error": "TEXT",
        "created_at": "TIMESTAMP"
    }

    for column, data_type in required_columns.items():

        if column not in columns:

            cursor.execute(
                f"ALTER TABLE request_logs "
                f"ADD COLUMN {column} {data_type}"
            )

    conn.commit()
    conn.close()


def save_log(data):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO request_logs (

            prompt,
            response,
            model,
            provider,

            input_tokens,
            output_tokens,

            latency,
            cost,

            complexity,
            route_reason,

            success,
            error

        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (

        data.get("prompt"),
        data.get("response"),
        data.get("model"),
        data.get("provider"),

        data.get("input_tokens", 0),
        data.get("output_tokens", 0),

        data.get("latency", 0),
        data.get("cost", 0),

        data.get("complexity"),
        data.get("route_reason"),

        data.get("success", False),
        data.get("error")

    ))

    conn.commit()
    conn.close()
