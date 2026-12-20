import mysql.connector
from flask import current_app


def connect():
    return mysql.connector.connect(**current_app.config["DATABASE_CONFIG"])


def query(sql, params=(), one=False, commit=False):
    conn = connect()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        result = cur.fetchone() if one else cur.fetchall()
        if commit:
            conn.commit()
            result = cur.lastrowid
        return result
    finally:
        conn.close()
