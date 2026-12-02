"""Database configuration kept for compatibility with the project structure.
The Flask application reads DATABASE_URL or DB_HOST/POSTGRES_* variables in app.py.
"""
'''
import os

DATABASE_URL = os.environ.get("postgresql://university_admin:z2a0ji081QaPeKicCy4wnb53tg2zK3sI@dpg-dc7ickh7lnhs73aa1b80-a/university_f5do")
DB_HOST = os.environ.get("DB_HOST", "dpg-dc7ickh7lnhs73aa1b80-a")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("POSTGRES_DB", "university_f5do")
DB_USER = os.environ.get("POSTGRES_USER", "university_admin")
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "z2a0ji081QaPeKicCy4wnb53tg2zK3sI")
'''
import os

DATABASE_URL = os.environ.get("DATABASE_URL")

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("POSTGRES_DB", "university_f5do")
DB_USER = os.environ.get("POSTGRES_USER", "university_admin")
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "")