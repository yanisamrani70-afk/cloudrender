import os

DATABASE_URL = os.environ.get("DATABASE_URL")

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = os.environ.get("DB_PORT", "5432")

DB_NAME = os.environ.get("POSTGRES_DB", "university_f5do")
DB_USER = os.environ.get("POSTGRES_USER", "university_admin")
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "")