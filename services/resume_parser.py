"""Extract conservative candidate facts from text-based PDFs. No OCR or external API."""
import re
from pathlib import Path
from typing import BinaryIO

import pdfplumber
from pydantic import BaseModel, Field


class CandidateProfile(BaseModel):
    name: str = ''
    skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    target_roles: list[str] = Field(default_factory=list)
    preferred_location: str = ''
    institutions: list[str] = Field(default_factory=list)
    past_companies: list[str] = Field(default_factory=list)
    outreach_goal: str = 'Explore internship or entry-level opportunities'


# Explicit vocabulary, not an exhaustive list of all possible skills.
SKILLS = (
    'Python', 'SQL', 'PostgreSQL', 'MySQL', 'SQLite', 'MongoDB', 'Redis',
    'ETL', 'ELT', 'CDC', 'Apache Kafka', 'Kafka', 'Apache Spark', 'PySpark',
    'Spark', 'Airflow', 'dbt', 'Pandas', 'NumPy', 'AWS', 'Azure', 'GCP',
    'Snowflake', 'BigQuery', 'Databricks', 'Docker', 'Kubernetes', 'Git',
    'Java', 'JavaScript', 'TypeScript', 'React', 'Node.js', 'FastAPI',
    'Flask', 'Django', 'HTML', 'CSS', 'REST API', 'APIs', 'C++', 'C#',
    'Linux', 'Machine Learning', 'Deep Learning', 'Computer Vision',
    'NLP', 'LLM', 'PyTorch', 'TensorFlow', 'Scikit-learn', 'OpenTelemetry',
    'Data Engineering', 'Data Pipelines', 'Data Integration', 'Data Quality',
    'Data Governance', 'Data Modeling', 'Data Modelling', 'Data Warehouse',
    'Observability', 'Data Analytics', 'Power BI', 'Tableau', 'Streamlit',
    'Hadoop', 'Hive', 'Apache Flink', 'Terraform', 'CI/CD', 'Excel',
)
HEADINGS = {
    'education': 'education', 'academic background': 'education',
    'academic qualifications': 'education', 'academics': 'education',
    'skills': 'skills', 'technical skills': 'skills', 'core skills': 'skills',
    'technical expertise': 'skills', 'skills and technologies': 'skills',
    'experience': 'experience', 'work experience': 'experience',
    'professional experience': 'experience', 'internships': 'experience',
    'internship experience': 'experience', 'employment': 'experience',
    'projects': 'projects', 'academic projects': 'projects',
    'personal projects': 'projects', 'technical projects': 'projects',
    'selected projects': 'projects', 'relevant projects': 'projects',
    'interests': 'interests', 'technical interests': 'interests',
    'certifications': 'other', 'achievements': 'other', 'awards': 'other',
    'summary': 'other', 'profile': 'other', 'objective': 'other',
    'publications': 'other', 'research publication': 'other', 'research publications': 'other',
    'leadership': 'other', 'technical leadership': 'other', 'languages': 'other', 'activities': 'other',
    'positions of responsibility': 'other', 'contact': 'other',
}


def has_phrase(text: str, phrase: str) -> bool:
    if not phrase.strip():
        return False
    # Word boundaries that also handle punctuation-bearing skills like C++.
    return bool(re.search(r'(?<!\w)' + re.escape(phrase) + r'(?!\w)', text, re.I))


def extract_pdf_text(source: str | Path | BinaryIO) -> str:
    with pdfplumber.open(source) as pdf:
        if len(pdf.pages) > 20:
            raise ValueError('MVP supports resumes of up to 20 pages.')
        text = '\n'.join(page.extract_text(x_tolerance=2) or '' for page in pdf.pages)
    if not text.strip():
        raise ValueError('No extractable text. Scanned/image-only PDFs are not supported.')
    return text


def parse_resume_text(text: str) -> CandidateProfile:
    if not text.strip():
        raise ValueError('Resume text is empty.')
    sections: dict[str, list[str]] = {k: [] for k in ('education', 'skills', 'experience', 'projects', 'interests', 'other')}
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    current = 'other'
    for line in lines:
        # Recognise standalone headings and headings followed by a colon.
        label, sep, rest = line.partition(':')
        heading = re.sub(r'\s+', ' ', label.strip()).casefold()
        if heading in HEADINGS and (sep or line.casefold() == heading):
            current = HEADINGS[heading]
            if rest.strip():
                sections[current].append(rest.strip())
        else:
            sections[current].append(line)
    # Prefer explicit skill section; scan other resume sections for known mentions too.
    skills = sorted({skill for skill in SKILLS if has_phrase(text, skill)}, key=str.casefold)
    # Canonical aliases; do not count Spark/Kafka twice.
    if 'Apache Kafka' in skills and 'Kafka' in skills:
        skills.remove('Kafka')
    if 'Apache Spark' in skills and 'Spark' in skills:
        skills.remove('Spark')
    # First-line name is a suggestion only; never invent a name from an email.
    first = lines[0]
    name = first if re.fullmatch(r"[^\W\d_]+(?:[ .’'\-]+[^\W\d_]+){1,5}", first, re.UNICODE) and first.casefold() not in HEADINGS else ''
    if name.casefold() in {'curriculum vitae', 'resume', 'data engineer', 'software engineer'}:
        name = ''
    return CandidateProfile(name=name, skills=skills, education=sections['education'],
                            experience=sections['experience'], projects=sections['projects'],
                            interests=sections['interests'])

