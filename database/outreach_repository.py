"""Persistence using the existing four-table schema."""
from database.connection import get_connection
from psycopg.types.json import Jsonb


def list_profiles():
    with get_connection() as conn:
        return conn.execute('SELECT id, name FROM user_profiles ORDER BY id').fetchall()


def save_draft(user_id, founder_id, draft, evidence, mode):
    with get_connection() as conn:
        return conn.execute('''INSERT INTO outreach (user_id, founder_id, subject, body, match_evidence)
          VALUES (%s,%s,%s,%s,%s) RETURNING id''', (user_id, founder_id, draft.subject, draft.body, Jsonb({**evidence,'generation_mode':mode}))).fetchone()['id']


def approve_draft(id, user_id):
    with get_connection() as conn:
        row = conn.execute("UPDATE outreach SET status='approved', updated_at=NOW() WHERE id=%s AND user_id=%s AND status='draft' RETURNING id", (id,user_id)).fetchone()
        if not row: raise ValueError('Draft is already approved or processed. Create a new draft if needed.')


def finish_draft(id, user_id, recipient=None, message_id=None, error=None):
    status = 'failed' if error else 'test_sent'
    with get_connection() as conn:
        row = conn.execute('''UPDATE outreach SET status=%s, actual_recipient=%s, message_id=%s, error_message=%s,
          sent_at=CASE WHEN %s='test_sent' THEN NOW() ELSE NULL END, updated_at=NOW() WHERE id=%s AND user_id=%s AND status='approved' RETURNING id''',
          (status, recipient, message_id, error, status, id, user_id)).fetchone()
        if row is None:
            raise ValueError('Approved outreach record not found.')


def history(user_id):
    with get_connection() as conn:
        return conn.execute('''SELECT o.id,f.name AS founder,s.name AS company,o.subject,o.body,o.status,o.actual_recipient,
            o.created_at,o.sent_at,o.follow_up_notes,o.error_message FROM outreach o JOIN founders f ON o.founder_id=f.id
            JOIN startups s ON f.startup_id=s.id WHERE o.user_id=%s ORDER BY o.id DESC''',(user_id,)).fetchall()


def save_note(id,user_id,note):
    with get_connection() as conn:
        row = conn.execute('UPDATE outreach SET follow_up_notes=%s,updated_at=NOW() WHERE id=%s AND user_id=%s RETURNING id',(note,id,user_id)).fetchone()
        if row is None:
            raise ValueError('Outreach record not found.')
