import pytest
from services.semantic_matching import rank_semantic, cosine
from services.resume_parser import CandidateProfile
from services.local_ai import AIUnavailable
from services.outreach_service import Draft, send_test, template_draft


def test_cosine():
    assert cosine([1,0],[2,0]) == 1
    assert cosine([1,0],[0,1]) == 0
    with pytest.raises(AIUnavailable): cosine([0,0],[1,0])


def row(id, tags, expertise):
    return {'founder_id':id,'founder_name':id,'company_name':id,'role':'Founder','industry':'Technology','details':{'technical_tags':tags},'background':{'expertise':expertise}}


def test_semantic_scoring_uses_model_vectors_not_dictionary():
    def fake(xs):
        return [[1,0] if any(t in x for t in ['ETL','data engineering']) else [0,1] for x in xs]
    result = rank_semantic(CandidateProfile(skills=['ETL']),[row('data',['data engineering'],['data engineering']),row('ui',['frontend'],[])],encoder=fake)
    assert result[0]['founder_id']=='data'
    assert result[0]['breakdown']['technical']==35
    assert result[0]['match_evidence']['founder_skill_matches'][0]['candidate_cues']==['ETL']
    assert result[1]['breakdown']['technical']==0


def test_company_not_founder_evidence():
    result=rank_semantic(CandidateProfile(skills=['ETL']),[row('data',['data engineering'],[])],encoder=lambda xs:[[1,0] for x in xs])[0]
    assert result['breakdown']['technical']==25
    assert result['match_evidence']['founder_skill_matches']==[]


def test_no_silent_fallback():
    def fail(xs): raise AIUnavailable('offline')
    with pytest.raises(AIUnavailable): rank_semantic(CandidateProfile(skills=['ETL']),[row('x',['ETL'],[])],encoder=fail)


def test_test_recipient_must_be_own(monkeypatch):
    monkeypatch.setenv('SMTP_USER','self@example.com'); monkeypatch.setenv('TEST_EMAIL','someone@example.com'); monkeypatch.setenv('SMTP_PASSWORD','fake')
    with pytest.raises(ValueError): send_test(Draft(subject='Hello',body='Test'))


def test_template_draft():
    m=row('data',['data engineering'],[]); m['match_evidence']={'company_skill_matches':[{'candidate_cues':['ETL'],'source_term':'data engineering'}]}
    d=template_draft(CandidateProfile(name='Candidate'),m)
    assert 'ETL' in d.body and 'data engineering' in d.body
