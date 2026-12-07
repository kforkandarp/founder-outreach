from services.semantic_matching import project_evidence, rank_semantic, select_recommendations
from services.resume_parser import CandidateProfile
from services import outreach_service
import pytest


def test_project_wrap_and_title():
    lines = ['Analytics Platform', '◦ Built a data warehouse with', 'quality checks.', '◦ Processed structured data.', 'Security Gateway', '◦ Implemented an autho-', 'rization layer.']
    assert project_evidence(lines) == ['Analytics Platform: Built a data warehouse with quality checks.', 'Analytics Platform: Processed structured data.', 'Security Gateway: Implemented an authorization layer.']


def test_diverse_selection_preserves_rank_and_allows_full_view():
    rows = [{'founder_id':'a','startup_id':'x','score':40},{'founder_id':'b','startup_id':'x','score':39},{'founder_id':'c','startup_id':'y','score':35}]
    assert [r['founder_id'] for r in select_recommendations(rows, 5, True)] == ['a','c']
    assert [r['founder_id'] for r in select_recommendations(rows, 5)] == ['a','b','c']


def test_context_used_and_repeated_cue_not_counted():
    calls = []
    def fake(xs):
        calls.extend(xs)
        return [[0,1] if 'unrelated' in x else [1,0] for x in xs]
    row = {'founder_id':'x','company_name':'Example','industry':'Data','description':'Data integration platform','details':{'technical_tags':['data quality','data integration']},'background':{}}
    profile = CandidateProfile(skills=['SQL','unrelated'], projects=['Lakehouse','◦ Built data pipelines with','SQL.'])
    match = rank_semantic(profile,[row],encoder=fake)[0]
    assert 'search_query: Lakehouse: Built data pipelines with SQL.' in calls
    assert 'search_document: data quality. Company product: Data integration platform' in calls
    assert len(match['match_evidence']['company_skill_matches']) == 1
    assert match['breakdown']['technical'] == 12.5
    assert match['match_evidence']['similarity_floor'] == .45


def test_floor_rejects_low_similarity():
    row = {'founder_id':'x','company_name':'Example','industry':'Data','details':{'technical_tags':['data engineering']},'background':{}}
    def fake(xs): return [[1,0] if 'search_query:' in x else [.6,.8] for x in xs]
    assert rank_semantic(CandidateProfile(skills=['ETL']),[row],encoder=fake,floor=.7)[0]['breakdown']['technical'] == 0
    assert rank_semantic(CandidateProfile(skills=['ETL']),[row],encoder=fake,floor=.45)[0]['breakdown']['technical'] > 0
    with pytest.raises(ValueError): rank_semantic(CandidateProfile(),[row],encoder=fake,floor=1)


def test_overclaim_falls_back(monkeypatch):
    m = {'founder_name':'Example Founder','company_name':'Example Data','industry':'Data','match_evidence':{}}
    monkeypatch.setattr(outreach_service,'generate_json',lambda *args: outreach_service.OutreachPitch(pitch='I specialize in data observability.'))
    draft,mode=outreach_service.generate_draft(CandidateProfile(name='Candidate'),m)
    assert mode.startswith('Jinja2 fallback:') and 'specialize' not in draft.body
    monkeypatch.setattr(outreach_service,'generate_json',lambda *args: outreach_service.OutreachPitch(pitch='I built a SQL project and am interested in data integration.'))
    draft,mode=outreach_service.generate_draft(CandidateProfile(name='Candidate'),m)
    assert mode.startswith('Ollama:') and draft.subject=='Exploring opportunities at Example Data'
