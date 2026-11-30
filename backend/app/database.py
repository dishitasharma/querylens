
import os

import psycopg
from dotenv import load_dotenv


# Load environment variables from the backend/.env file.
load_dotenv()


def get_database_connection():
    """
    Establish a connection using the application database role.
    """

    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        connect_timeout=5,
    )


def get_readonly_database_connection():
    """
    Establish a connection using the restricted query analysis role.
    """

    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_READONLY_USER"),
        password=os.getenv("DB_READONLY_PASSWORD"),
        connect_timeout=5,
    )
