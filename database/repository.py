"""Database operations for the Streamlit app and semantic ranking CLI."""
from services.resume_parser import CandidateProfile


def save_profile(profile: CandidateProfile, user_id: int | None = None) -> int:
    from database.connection import get_connection
    from psycopg.types.json import Jsonb
    if not profile.name.strip():
        raise ValueError('A confirmed candidate name is required.')
    data = Jsonb(profile.model_dump(mode='json', exclude={'name'}))
    with get_connection() as conn:
        with conn.cursor() as cur:
            if user_id is None:
                cur.execute('INSERT INTO user_profiles (name, profile_data) VALUES (%s, %s) RETURNING id',
                            (profile.name.strip(), data))
            else:
                cur.execute('UPDATE user_profiles SET name=%s, profile_data=%s, updated_at=NOW() WHERE id=%s RETURNING id',
                            (profile.name.strip(), data, user_id))
            row = cur.fetchone()
            if row is None:
                raise ValueError('Candidate profile does not exist.')
            return row['id']


def get_profile(user_id: int) -> CandidateProfile:
    from database.connection import get_connection
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT name, profile_data FROM user_profiles WHERE id=%s', (user_id,))
            row = cur.fetchone()
    if row is None:
        raise ValueError('Candidate profile does not exist.')
    return CandidateProfile.model_validate({**row['profile_data'], 'name': row['name']})


def get_founders() -> list[dict]:
    from database.connection import get_connection
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('''SELECT f.id AS founder_id, f.name AS founder_name, f.role,
                f.background, f.source_url AS founder_source_url,
                s.id AS startup_id, s.name AS company_name, s.industry, s.location,
                s.description, s.details, s.domain, s.source_url AS company_source_url
                FROM founders f JOIN startups s ON s.id = f.startup_id
                ORDER BY f.id''')
            return cur.fetchall()
