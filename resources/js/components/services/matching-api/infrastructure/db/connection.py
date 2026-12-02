# ==========================================
# Raymoch Matching Engine
# MySQL Database Connection
# ==========================================
#
# Purpose:
# Provides the Matching Engine integration
# layer with a reusable connection to the
# Raymoch MySQL database.
#
# This module belongs to infrastructure.
# Matching calculations must not query
# MySQL directly.
# ==========================================

import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv


# ------------------------------------------
# Load Matching-Engine-specific environment
# ------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / "matching_engine.env"

load_dotenv(ENV_FILE, override=True)


# ------------------------------------------
# Database Connection
# ------------------------------------------

def get_connection():
    """
    Return a new connection to the Raymoch
    MySQL database.
    """

    required_variables = (
        "MYSQL_HOST",
        "MYSQL_USER",
        "MYSQL_DATABASE",
    )

    missing = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing:
        raise RuntimeError(
            "Missing required database environment variables: "
            + ", ".join(missing)
        )

    return pymysql.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        port=int(os.getenv("MYSQL_PORT", 3306)),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
        connect_timeout=10,
        read_timeout=30,
        write_timeout=30,
    )


# ------------------------------------------
# Connection Test
# ------------------------------------------

def test_connection():
    """
    Test the Matching Engine database
    connection without modifying data.
    """

    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    DATABASE() AS database_name,
                    VERSION() AS mysql_version;
                """
            )

            result = cursor.fetchone()

        print(
            {
                "status": "success",
                "message": (
                    "Matching Engine connected "
                    "to MySQL successfully."
                ),
                "database": result["database_name"],
                "mysql_version": result["mysql_version"],
            }
        )

    except Exception as error:
        print(
            {
                "status": "error",
                "message": str(error),
            }
        )

    finally:
        if connection:
            connection.close()


# ------------------------------------------
# Direct Execution
# ------------------------------------------

if __name__ == "__main__":
    test_connection()




