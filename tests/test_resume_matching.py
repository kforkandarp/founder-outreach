from io import BytesIO
import pytest
from services.resume_parser import parse_resume_text, has_phrase, CandidateProfile
from services.semantic_matching import rank_semantic

def fake_encoder(xs):
    return [[1.,0.] if any(w in x.casefold() for w in ("etl", "data engineering", "data engineer", "data infrastructure", "data pipeline")) else [0.,1.] for x in xs]

def score_founder(profile, row):
    return rank_semantic(profile, [row], encoder=fake_encoder)[0]

def rank_founders(profile, rows, limit=5):
    return rank_semantic(profile, rows, limit, encoder=fake_encoder)


def test_parse_sections():
    profile = parse_resume_text('Example Candidate\nEDUCATION\nB.Tech\nTECHNICAL SKILLS: Python, SQL, C++\nPROJECTS\nETL pipeline\nEXPERIENCE\nIntern at Example')
    assert profile.name == 'Example Candidate'
    assert {'Python', 'SQL', 'C++', 'ETL'} <= set(profile.skills)
    assert profile.education == ['B.Tech']
    assert profile.projects == ['ETL pipeline']
    assert profile.experience == ['Intern at Example']
    assert not profile.institutions
    assert not profile.target_roles


def test_empty_text():
    with pytest.raises(ValueError):
        parse_resume_text('  ')


def test_skill_boundaries():
    assert not has_phrase('PostgreSQL', 'SQL')
    assert has_phrase('Python, C++ and SQL', 'C++')


def record(fid, industry, tags, expertise=(), education=()):
    return {'founder_id': fid, 'founder_name': fid, 'role': 'Founder', 'company_name': fid,
            'industry': industry, 'location': 'India', 'details': {'technical_tags': tags},
            'background': {'expertise': list(expertise), 'education': list(education)}}


def test_ranking_changes_by_profile():
    rows = [record('data', 'Data Infrastructure', ['etl', 'data pipelines'], ['data engineering']),
            record('ai', 'AI Infrastructure', ['computer vision', 'deep learning'], ['computer vision'])]
    de = CandidateProfile(skills=['ETL', 'Data Engineering'], target_roles=['Data Engineer'], projects=['ETL pipelines'])
    ai = CandidateProfile(skills=['Computer Vision', 'Deep Learning'], target_roles=['AI Engineer'], projects=['Computer Vision'])
    assert rank_founders(de, rows)[0]['founder_id'] == 'data'
    assert rank_founders(ai, rows)[0]['founder_id'] == 'ai'


def test_missing_evidence_zero_and_exact_school():
    r = record('x', 'FinTech', [], education=['IIT Delhi'])
    assert score_founder(CandidateProfile(), r)['score'] == 0
    assert score_founder(CandidateProfile(institutions=[' iit  DELHI ']), r)['breakdown']['shared_background'] == 20


def test_stable_tie_and_limit():
    rows = [record('b', 'FinTech', []), record('a', 'FinTech', [])]
    assert rank_founders(CandidateProfile(), rows, 1)[0]['founder_id'] == 'a'
