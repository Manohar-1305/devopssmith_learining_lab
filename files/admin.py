import os
import re
import secrets

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from functools import wraps
@@ -56,43 +56,117 @@ def _now():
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
@@ -144,7 +218,7 @@ def track_activity():
    conn = get_db()

    try:
        cur = conn.cursor()

        if not session.get("_login_logged"):
            cur.execute(
@@ -456,22 +530,6 @@ def admin_dashboard():
        """, (day_ago,))

        stats = dict(cur.fetchone())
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
@@ -518,7 +576,6 @@ def admin_dashboard():
        activity=activity,
        by_lab=by_lab,
        stats=stats,
        document_feedback=document_feedback,
    )


@@ -589,7 +646,7 @@ def admin_payment(pid):
        conn = get_db()

        try:
            cur = conn.cursor()

            cur.execute(
                "UPDATE payments SET status = %s WHERE id = %s",
@@ -639,7 +696,7 @@ def contribute_submit():
        conn = get_db()

        try:
            cur = conn.cursor()

            cur.execute(
                """
@@ -663,7 +720,7 @@ def contribute_submit():
                "success",
            )

        except psycopg2.IntegrityError:
            conn.rollback()
            flash(
                "This reference number was already submitted.",
@@ -678,4 +735,3 @@ def contribute_submit():
            conn.close()

    return redirect(url_for("contribute"))
