"""Validate curated CSVs and upsert both tables in one transaction."""
from datetime import date
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, Field, HttpUrl
from psycopg.types.json import Jsonb
from database.connection import get_connection

DATA_DIR = Path(__file__).resolve().parents[1] / 'data'

class Startup(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    industry: str = Field(min_length=1)
    location: str = ''
    description: str = ''
    technical_tags: str = ''
    source_url: HttpUrl
    location_source_url: HttpUrl
    checked_at: date

class Founder(BaseModel):
    id: str = Field(min_length=1)
    startup_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    background: str = ''
    education: str = ''
    expertise: str = ''
    past_companies: str = ''
    source_url: HttpUrl
    checked_at: date


def read_records(filename, model):
    df = pd.read_csv(DATA_DIR / filename, dtype=str, keep_default_na=False)
    return [model.model_validate({k: v.strip() for k, v in row.items()})
            for row in df.to_dict(orient='records')]


def tags(value):
    return sorted({item.strip().lower() for item in value.split('|') if item.strip()})


def require_unique(values, label):
    if len(values) != len(set(values)):
        raise ValueError(f'Duplicate {label} in input CSVs')


def load_seed():
    startups = read_records('startups.csv', Startup)
    founders = read_records('founders.csv', Founder)
    if not startups or not founders:
        raise ValueError('Both CSVs must contain records')
    require_unique([s.id for s in startups], 'startup ID')
    require_unique([s.domain.lower() for s in startups], 'domain')
    require_unique([f.id for f in founders], 'founder ID')
    require_unique([(f.startup_id, f.name.casefold()) for f in founders], 'founder within startup')
    startup_ids = {s.id for s in startups}
    for f in founders:
        if f.startup_id not in startup_ids:
            raise ValueError(f'Unknown startup {f.startup_id} for {f.id}')
    return startups, founders


STARTUP_SQL = '''
INSERT INTO startups (id, name, domain, industry, location, description,
                      details, source_url, checked_at)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name, domain = EXCLUDED.domain,
    industry = EXCLUDED.industry, location = EXCLUDED.location,
    description = EXCLUDED.description, details = EXCLUDED.details,
    source_url = EXCLUDED.source_url, checked_at = EXCLUDED.checked_at;
'''

FOUNDER_SQL = '''
INSERT INTO founders (id, startup_id, name, role, background, source_url, checked_at)
VALUES (%s,%s,%s,%s,%s,%s,%s)
ON CONFLICT (id) DO UPDATE SET
    startup_id = EXCLUDED.startup_id, name = EXCLUDED.name,
    role = EXCLUDED.role, background = EXCLUDED.background,
    source_url = EXCLUDED.source_url, checked_at = EXCLUDED.checked_at;
'''


def ingest():
    startups, founders = load_seed()
    print(f'[INFO] Validated {len(startups)} startups and {len(founders)} founders')
    with get_connection() as conn:
        with conn.cursor() as cur:
            for s in startups:
                details = {'technical_tags': tags(s.technical_tags),
                           'location_source_url': str(s.location_source_url)}
                cur.execute(STARTUP_SQL, (s.id, s.name, s.domain.lower(), s.industry,
                            s.location, s.description, Jsonb(details), str(s.source_url), s.checked_at))
            for f in founders:
                background = {'summary': f.background, 'education': [v.strip() for v in f.education.split('|') if v.strip()],
                              'past_companies': [v.strip() for v in f.past_companies.split('|') if v.strip()],
                              'expertise': tags(f.expertise)}
                cur.execute(FOUNDER_SQL, (f.id, f.startup_id, f.name, f.role,
                            Jsonb(background), str(f.source_url), f.checked_at))
            cur.execute('SELECT (SELECT COUNT(*) FROM startups) AS startups, '
                        '(SELECT COUNT(*) FROM founders) AS founders')
            counts = cur.fetchone()
    print(f"[SUCCESS] Database totals: {counts['startups']} startups, {counts['founders']} founders")


if __name__ == '__main__':
    ingest()
