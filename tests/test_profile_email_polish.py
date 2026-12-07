from services import profile_ai, outreach_service
from services.resume_parser import CandidateProfile, parse_resume_text
from services.semantic_matching import rank_semantic


def test_grouped_skills_and_wrapped_lines():
    text = '''Example Candidate
Technical Skills
◦ LLMs & Agents: LangGraph, LangChain, RAG (Agentic & Hybrid),
FAISS, LLM APIs (Groq: GPT-OSS)
◦ Languages & Cloud: Python (NumPy, Pandas), AWS (EC2, S3), SQL
Projects
Built a pipeline'''
    skills = profile_ai.explicit_skills(text)
    assert {'LangGraph','LangChain','RAG (Agentic & Hybrid)','FAISS','LLM APIs (Groq: GPT-OSS)','Python','NumPy','Pandas','AWS','EC2','S3','SQL'} <= set(skills)
    assert all(not x.startswith('LLMs & Agents:') for x in skills)
    assert profile_ai.merge_skills(['Python','SQL'], ['python','ELT','T-SQL',' ']) == ['Python','SQL','ELT','T-SQL']
    assert profile_ai.merge_skills(['Prompt Engineering'], ['PromptEngineering']) == ['Prompt Engineering']


def test_source_sections_preserved_when_ai_omits_them(monkeypatch):
    text = '''Example Candidate
Technical Skills
Python, SQL
Projects
Analytics Platform
Built a data pipeline with 18 data quality checks.
Research Publication
Example article
Experience
Internship program
Configured cloud resources.
Education
Example University
B.Tech'''
    monkeypatch.setattr(profile_ai, 'extract_pdf_text', lambda source: text)
    monkeypatch.setattr(profile_ai, 'generate_json', lambda *args: CandidateProfile(name='Example Candidate', skills=['Agents: LangGraph, LangChain'], projects=['Analytics Platform'], past_companies=['Example University']))
    p, mode = profile_ai.extract_profile(None)
    assert 'Built a data pipeline with 18 data quality checks.' in p.projects
    assert 'Example article' not in p.projects
    assert p.education and p.experience
    assert not p.past_companies
    assert {'Python','SQL','LangGraph','LangChain'} <= set(p.skills)
    assert mode.startswith('Ollama-assisted')


def match():
    return {'founder_name':'Example Founder', 'company_name':'Example Data','industry':'Data Infrastructure','match_evidence':{},'description':'Data integration platform'}


def test_correct_sender_and_recipient(monkeypatch):
    monkeypatch.setattr(outreach_service, 'generate_json', lambda *args: outreach_service.OutreachPitch(pitch='I built a pipeline with SQL and am interested in your data integration platform.'))
    draft, mode = outreach_service.generate_draft(CandidateProfile(name='Example Candidate'),match())
    assert draft.body.startswith('Hi Example,\n\nI’m Example Candidate,')
    assert draft.body.endswith('Best regards,\nExample Candidate')
    assert 'Example Data' in draft.subject
    assert mode.startswith('Ollama:')


def test_role_reversal_rejected(monkeypatch):
    monkeypatch.setattr(outreach_service, 'generate_json', lambda *args: outreach_service.OutreachPitch(pitch='I noticed your skills in Python. You would be a great fit for a job here.'))
    draft, mode = outreach_service.generate_draft(CandidateProfile(name='Example Candidate'),match())
    assert mode.startswith('Jinja2 fallback:')
    assert 'You would be a great fit' not in draft.body


def test_multiple_location_preferences():
    row={'founder_id':'f','founder_name':'Example Founder','company_name':'Example Data','industry':'Data','location':'Bengaluru, India','details':{},'background':{}}
    result = rank_semantic(CandidateProfile(preferred_location='India | Remote'),[row],encoder=lambda xs: [[1,0] for x in xs])[0]
    assert result['breakdown']['location'] == 5
    assert result['match_evidence']['location_match'] == 'India'
