import os
import re
import secrets

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from functools import wraps
def _now():
    return datetime.now(timezone.utc).isoformat()

def _get_cursor(conn):
    return conn.cursor(cursor_factory=RealDictCursor)


def init_tracking():
    conn = get_db()

    try:
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS logins (
                id BIGSERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                at TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS lab_visits (
                id BIGSERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                lab TEXT NOT NULL,
                at TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id BIGSERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                amount NUMERIC(12, 2) NOT NULL,
                utr TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL
            )
        """)

        conn.commit()
        cur.close()
def track_activity():
    conn = get_db()

    try:
        cur = conn.cursor()

        if not session.get("_login_logged"):
            cur.execute(
def admin_dashboard():
        """, (day_ago,))

        stats = dict(cur.fetchone())

        cur.execute("""
            CREATE TABLE IF NOT EXISTS document_feedback (
                id BIGSERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                lab_name TEXT NOT NULL,
                document_name TEXT NOT NULL,
                rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
                feedback TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE (user_id, lab_name, document_name)
            )
        """)
        conn.commit()

        cur.execute("""
            SELECT
                f.lab_name,
                f.document_name,
                f.user_id,
                u.username,
                u.email,
                f.rating,
                f.feedback,
                f.created_at,
                f.updated_at
            FROM document_feedback f
            LEFT JOIN users u ON u.id = f.user_id
            ORDER BY f.updated_at DESC
        """)
        document_feedback = cur.fetchall()
        cur.close()

    finally:
def admin_dashboard():
        activity=activity,
        by_lab=by_lab,
        stats=stats,
        document_feedback=document_feedback,
    )


def admin_payment(pid):
        conn = get_db()

        try:
            cur = conn.cursor()

            cur.execute(
                "UPDATE payments SET status = %s WHERE id = %s",
def contribute_submit():
        conn = get_db()

        try:
            cur = conn.cursor()

            cur.execute(
                """
def contribute_submit():
                "success",
            )

        except psycopg2.IntegrityError:
            conn.rollback()
            flash(
                "This reference number was already submitted.",
def contribute_submit():
            conn.close()

    return redirect(url_for("contribute"))
