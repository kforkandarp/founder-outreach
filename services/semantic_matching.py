"""Semantic ranking, with factual overlap kept separate. No manual concept dictionary."""
import math
import re
from services.local_ai import embed, embed_name, AIUnavailable
from services.resume_parser import CandidateProfile, has_phrase


def normal(s):
    return ' '.join(s.casefold().split())


def unique(values):
    return list(dict.fromkeys(str(v).strip()[:700] for v in values if str(v).strip()))


def cosine(a, b):
    if not a or len(a) != len(b):
        raise AIUnavailable('Invalid embedding dimensions.')
    norm = math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
    if not norm or not math.isfinite(norm):
        raise AIUnavailable('Invalid embedding vector.')
    s = sum(x*y for x,y in zip(a,b))/norm
    if not math.isfinite(s):
        raise AIUnavailable('Invalid similarity.')
    return max(-1., min(1., s))



# This is layout repair, not a dictionary of skill relationships.
_BULLET = re.compile(r'^\s*[•◦▪●○·°*–-]\s*')

def project_evidence(lines):
    """Rejoin wrapped PDF bullets and attach a nearby project title when available.

    The confirmed profile is unchanged; this only prepares the ranking input.
    For plain unbulleted entries, retain the original text.
    """
    lines = [line.strip() for value in lines for line in str(value).splitlines() if line.strip()]
    result, title, current = [], '', ''
    def flush():
        if current:
            result.append(f'{title}: {current}' if title else current)
    for i, line in enumerate(lines):
        if _BULLET.match(line):
            flush()
            current = _BULLET.sub('', line, count=1)
        elif i+1 < len(lines) and _BULLET.match(lines[i+1]) and not line.endswith(('.', '!', '?')):
            flush()
            current, title = '', line
        elif current:
            if current.endswith('-') and line[:1].islower():
                current = current[:-1] + line
            else:
                current += ' ' + line
        else:
            result.append(line)
    flush()
    return unique(result)


def select_recommendations(matches, limit, diverse=False):
    ordered = sorted(matches, key=lambda m: (-m['score'], m['founder_id']))
    if not diverse:
        return ordered[:limit]
    seen, selected = set(), []
    for match in ordered:
        key = match.get('startup_id') or match.get('company_name') or match['founder_id']
        if key not in seen:
            selected.append(match)
            seen.add(key)
        if len(selected) >= limit:
            break
    return selected

def rank_semantic(profile: CandidateProfile, founders: list[dict], limit=5, encoder=embed, *, diverse=False, floor=0.45):
    if limit < 1:
        raise ValueError('Limit must be positive.')
    if not 0 <= floor < 1:
        raise ValueError('Similarity floor must be in [0, 1).')
    # Query/document prefixes recommended for Nomic retrieval. Batch unique texts.
    skills = unique(profile.skills)[:60]
    goals = unique(profile.target_roles + profile.interests)[:25]
    projects = project_evidence(profile.projects)[:40]
    rows = []
    documents = []
    for row in founders:
        tags = unique((row.get('details') or {}).get('technical_tags') or [])
        bg = row.get('background') or {}
        expertise = unique(bg.get('expertise') or [])
        company = unique([row.get('industry') or '', *tags, row.get('description') or ''])
        # Give project evidence professional context without inventing new facts.
        project_docs = {tag: f"{tag}. Company product: {row.get('description') or row.get('industry') or ''}" for tag in tags}
        rows.append((row, tags, expertise, company, project_docs))
        documents += tags + expertise + company + list(project_docs.values())
    qprefix, dprefix = 'search_query: ', 'search_document: '
    inputs = list(dict.fromkeys([qprefix+x for x in skills+goals+projects] + [dprefix+x for x in documents]))
    vectors = []
    for start in range(0, len(inputs), 24):
        vectors.extend(encoder(inputs[start:start+24]))
    if len(vectors) != len(inputs):
        raise AIUnavailable('Embedding batch incomplete.')
    lookup = dict(zip(inputs, vectors))

    def compare(candidates, source, documents=None):
        if not candidates or not source:
            return 0., []
        # Do not count one candidate phrase multiple times inside a dimension.
        # Greedy top-two matching over distinct candidate and source concepts.
        pairs = []
        for term in source:
            doc = documents[term] if documents else term
            for cue in candidates:
                score = cosine(lookup[qprefix+cue], lookup[dprefix+doc])
                pairs.append({'source_term': term, 'candidate_cues': [cue], 'cosine': score})
        pairs.sort(key=lambda p: (-p['cosine'], p['source_term'], p['candidate_cues'][0]))
        strongest, used_terms, used_cues = [], set(), set()
        slots = min(2, len(source), len(candidates))
        for pair in pairs:
            term, cue = normal(pair['source_term']), normal(pair['candidate_cues'][0])
            if pair['cosine'] <= floor:
                break
            if term in used_terms or cue in used_cues:
                continue
            strongest.append(pair)
            used_terms.add(term); used_cues.add(cue)
            if len(strongest) == slots:
                break
        value = sum((p['cosine']-floor)/(1-floor) for p in strongest)/slots
        return value, [{**p, 'cosine': round(p['cosine'], 4)} for p in strongest]

    matches = []
    for row, tags, expertise, company, project_docs in rows:
        bg = row.get('background') or {}
        a, ah = compare(skills, tags)
        b, bh = compare(skills, expertise)
        c, ch = compare(goals, company)
        d, dh = compare(projects, tags, project_docs)
        schools = {normal(v) for v in profile.institutions if v.strip()}
        employers = {normal(v) for v in profile.past_companies if v.strip()}
        shared = [v for v in bg.get('education', []) if normal(v) in schools]
        shared_employers = [v for v in bg.get('past_companies', []) if normal(v) in employers]
        loc = profile.preferred_location.strip()
        location_options = [v.strip() for v in loc.split('|') if v.strip()]
        location_match = next((v for v in location_options if has_phrase(row.get('location') or '', v)), '')
        location_hit = bool(location_match)
        breakdown = {'technical': round(25*a+10*b, 2), 'industry_interest': round(25*c, 2),
                     'shared_background': 20. if shared or shared_employers else 0.,
                     'project_relevance': round(15*d, 2), 'location': 5. if location_hit else 0.}
        reasons = []
        for label, evidence in [('Company product relevance', ah), ('Documented founder expertise relevance', bh),
                                ('Career goal relevance', ch), ('Project relevance', dh)]:
            for p in evidence:
                reasons.append(f"{label}: {p['candidate_cues'][0]} ↔ {p['source_term']} (cosine {p['cosine']:.2f})")
        if shared: reasons.append('Exact institution overlap: '+', '.join(shared))
        if shared_employers: reasons.append('Exact employer overlap: '+', '.join(shared_employers))
        if location_hit: reasons.append('Company location matches preference: '+location_match)
        matches.append({**row, 'score': round(sum(breakdown.values()), 2), 'breakdown': breakdown,
            'reasons': reasons or ['No strong supported similarity in the available data.'],
            'match_evidence': {'method': 'semantic_context_v2', 'embedding_model': embed_name(), 'similarity_floor': floor, 'company_skill_matches': ah,
              'founder_skill_matches': bh, 'domain_matches': ch, 'project_matches': dh,
              'shared_institutions': shared, 'shared_employers': shared_employers,
              'location_match': location_match, 'company_source_url': row.get('company_source_url'),
              'founder_source_url': row.get('founder_source_url')}})
    return select_recommendations(matches, limit, diverse)

if __name__ == '__main__':
    import argparse
    from database.repository import get_profile, get_founders
    p = argparse.ArgumentParser()
    p.add_argument('--profile-id', type=int)
    p.add_argument('--all-founders', action='store_true', help='Do not limit results to one per company')
    p.add_argument('--floor', type=float, default=0.45, help='Experimental similarity floor, not calibrated')
    args = p.parse_args()
    profile = get_profile(args.profile_id) if args.profile_id else CandidateProfile(name='Demo', skills=['ETL', 'SQL', 'PySpark'], target_roles=['Data Engineer'], projects=['Built ETL and CDC pipelines'], preferred_location='India')
    for m in rank_semantic(profile, get_founders(), diverse=not args.all_founders, floor=args.floor):
        print(f"{m['founder_name']} | {m['company_name']} | {m['score']} relevance points")
        for reason in m['reasons']: print(' -', reason)
