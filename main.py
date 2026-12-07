"""Founder Outreach: local single-user demo. Run: python -m streamlit run main.py"""
import os
from io import BytesIO
import streamlit as st
from services.resume_parser import CandidateProfile
from services.profile_ai import extract_profile, merge_skills
from services.semantic_matching import rank_semantic, select_recommendations
from services.local_ai import AIUnavailable
from services.outreach_service import Draft, generate_draft, send_test
from services.email_check import check_domain
from services.contact_evidence import read_evidence
from database.repository import get_profile, get_founders, save_profile
from database.outreach_repository import list_profiles, save_draft, approve_draft, finish_draft, history, save_note

st.set_page_config(page_title='Founder Outreach', page_icon='✉️', layout='wide')
st.title('Founder Outreach')
st.caption('Find relevant Indian startup founders • Local AI • Review-first outreach')
s = st.session_state
for key, val in {'profile':CandidateProfile(), 'uid':None, 'rev':0, 'matches':[], 'draft':None, 'draft_id':None, 'selected_match':None, 'mode':'', 'draft_rev':0, 'confirmed_profile':False}.items():
    if key not in s: s[key] = val


def clear_matches():
    s.matches = []
    s.draft = None
    s.draft_id = None
    s.selected_match = None


def install_profile(p, uid=None, confirmed=False):
    s.profile = p
    s.uid = uid
    s.confirmed_profile = confirmed
    s.rev += 1
    clear_matches()
    if uid and confirmed:
        st.query_params['profile'] = str(uid)
    else:
        st.query_params.pop('profile', None)


def split(v):
    return [x.strip() for x in v.replace('|','\n').splitlines() if x.strip()]

# Restore only a confirmed saved profile after refresh, not unsaved drafts.
if 'restore_attempted' not in s:
    s.restore_attempted = True
    saved = st.query_params.get('profile')
    if saved:
        try:
            install_profile(get_profile(int(saved)), int(saved), confirmed=True)
        except Exception:
            st.query_params.pop('profile', None)
            st.warning('Could not restore the saved profile. Use Load saved profile below.')

page = st.sidebar.radio('Workspace', ['1 · Background','2 · Discover founders','3 · Founder profile','4 · Review and send','5 · Outreach tracker'])
st.sidebar.caption('Local demo — all actual sends are restricted to your configured own mailbox.')
st.sidebar.write(f'Profile ID: {s.uid or "not saved"}')

if page == '1 · Background':
    st.header('Your background')
    st.caption('Load an existing profile to edit it, or start a new profile for a different candidate. Names are not unique identifiers.')
    if st.button('Start a new profile'):
        install_profile(CandidateProfile())
    try:
        profiles = list_profiles()
        if profiles:
            choices = {f"{r['id']} · {r['name']}":r['id'] for r in profiles}
            selected = st.selectbox('Existing profile', list(choices), index=next((i for i,k in enumerate(choices) if choices[k]==s.uid), 0))
            if st.button('Load saved profile'):
                install_profile(get_profile(choices[selected]), choices[selected], confirmed=True)
    except Exception:
        st.error('Database unavailable. Check PostgreSQL and .env.')
    uploaded = st.file_uploader('Upload a text-based PDF (not scanned)', type='pdf')
    if uploaded is not None and st.button('Extract resume with local AI'):
        try:
            if uploaded.size > 5*1024*1024: raise ValueError('PDF must be 5 MB or smaller.')
            with st.spinner('Extracting text and asking the local model...'):
                p, msg = extract_profile(BytesIO(uploaded.getvalue()))
            if s.uid is not None:
                if p.name and s.profile.name and p.name.casefold().strip() != s.profile.name.casefold().strip():
                    raise ValueError('Resume name differs. Start a new profile first.')
                p.skills = merge_skills(p.skills, s.profile.skills)
                for key in ('target_roles','preferred_location','interests','outreach_goal','institutions','past_companies'):
                    setattr(p,key,getattr(s.profile,key) or getattr(p,key))
            install_profile(p, s.uid, confirmed=False)
            st.info(msg)
        except ValueError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f'Extraction failed: {type(e).__name__}. Check that the PDF contains text.')
    p = s.profile
    st.subheader('Review and confirm extracted facts')
    st.caption('Select existing skills to keep; enter additional skills separately. Click Save confirmed profile below to submit; Enter adds a new line in text areas.')
    with st.form(f'profile_{s.rev}'):
        name = st.text_input('Name', p.name)
        available_skills = merge_skills([], p.skills)
        skills = st.multiselect('Existing skills (remove incorrect ones)', available_skills, default=available_skills)
        extra = st.text_area('Additional skills (one per line or separated by |)')
        roles = st.text_input('Target roles (separate with |)', ' | '.join(p.target_roles))
        interests = st.text_input('Interests (separate with |)', ' | '.join(p.interests))
        loc = st.text_input('Preferred location', p.preferred_location)
        education = st.text_area('Education', '\n'.join(p.education))
        schools = st.text_area('Confirmed institutions (one per line)', '\n'.join(p.institutions))
        experience = st.text_area('Experience', '\n'.join(p.experience))
        employers = st.text_area('Confirmed past employers (one per line)', '\n'.join(p.past_companies))
        projects = st.text_area('Projects', '\n'.join(p.projects), height=170)
        goal = st.text_input('Purpose of outreach', p.outreach_goal)
        confirmed = st.checkbox('I have reviewed and confirmed the information above.')
        submit = st.form_submit_button('Save confirmed profile', type='primary')
    if submit:
        if not confirmed or not name.strip():
            s.confirmed_profile = False
            clear_matches()
            st.warning('Confirm the profile and enter a name before saving.')
        else:
            new = CandidateProfile(name=name.strip(), skills=merge_skills(skills,split(extra)), target_roles=split(roles), interests=split(interests), preferred_location=loc, education=split(education), institutions=split(schools), experience=split(experience), past_companies=split(employers), projects=split(projects), outreach_goal=goal)
            try:
                uid = save_profile(new, s.uid)
                install_profile(new, uid, confirmed=True)
                st.rerun()
            except Exception:
                s.confirmed_profile = False
                clear_matches()
                st.error('Unable to save profile. Check database connectivity.')
    if s.uid and s.confirmed_profile: st.success(f'Confirmed saved profile #{s.uid} · {len(s.profile.skills)} skills. Go to Discover founders.')
    else: st.info('Profile changes are not confirmed. Review the fields, tick the confirmation box, and click Save confirmed profile.')

elif page == '2 · Discover founders':
    st.header('Discover founders')
    if not s.uid or not s.confirmed_profile: st.info('Save a confirmed profile first.'); st.stop()
    st.caption('Ranked by uncalibrated relevance points (maximum 100), not a probability, hiring likelihood or proof of shared expertise.')
    diverse = st.checkbox('Show one founder per company (broader discovery)', value=True)
    if st.button('Rank founders with local embeddings', type='primary'):
        clear_matches()
        try:
            with st.spinner('Embedding candidate and founder/company evidence...'):
                rows = get_founders()
                s.matches = rank_semantic(s.profile,rows,limit=max(1,len(rows)))
        except AIUnavailable as e: st.error(str(e)+' No rule-based ranking was substituted.')
        except Exception: st.error('Unable to rank. Check database and local model.')
    for i,m in enumerate(select_recommendations(s.matches,5 if diverse else 10,diverse),1):
        with st.container(border=True):
            a,b=st.columns([4,1]); a.subheader(f"{i}. {m['founder_name']}"); a.write(f"{m['role']} · {m['company_name']}"); b.metric('Relevance points', f"{m['score']:.1f}")
            for reason in m['reasons'][:3]: st.write('• '+reason.split(' (cosine ')[0])
            with st.expander('Evidence and score breakdown'):
                for reason in m['reasons']: st.write('• '+reason)
                for key,label,maximum in [('technical','Technical alignment',35),('industry_interest','Career alignment',25),('shared_background','Shared background',20),('project_relevance','Project relevance',15),('location','Location',5)]:
                    value=m['breakdown'][key]
                    st.progress(min(1.,max(0.,value/maximum)), text=f'{label}: {value:.2f} / {maximum}')
                st.caption('Cosine floor: 0.45 (provisional). Missing evidence earns no points.')
    if s.matches: st.info('Choose a recommended founder on the Founder profile page. All ranked founders are available there.')

elif page == '3 · Founder profile':
    st.header('Founder profile')
    if not s.matches: st.info('Rank founders on Discover first.'); st.stop()
    opts = {f"{m['founder_name']} · {m['company_name']}":m for m in s.matches}
    m = opts[st.selectbox('Select a founder',list(opts))]
    st.subheader(m['founder_name']); st.write(f"{m['role']} · {m['company_name']}")
    st.write(m.get('description') or 'Company description unavailable.')
    bg=m.get('background') or {}; st.write(bg.get('summary') or 'Individual background not available in seed data.')
    st.write('Documented expertise:', ', '.join(bg.get('expertise') or []) or 'Unknown')
    st.write('Education:', ', '.join(bg.get('education') or []) or 'Unknown')
    st.write('Past organisations:', ', '.join(bg.get('past_companies') or []) or 'Unknown')
    st.write('Company product tags:', ', '.join((m.get('details') or {}).get('technical_tags') or []))
    st.write('Company source:',m.get('company_source_url')); st.write('Founder source:',m.get('founder_source_url'))
    contact = read_evidence().get(m['founder_id'], {})
    st.write('Contact discovery:', contact.get('discovery', 'not_attempted').replace('_', ' '))
    st.write('Mailbox verification (recorded observation):', contact.get('mailbox_status', 'not_checked').replace('_', ' '))
    if contact.get('source_url'): st.write('Contact evidence source:', contact['source_url'])
    if contact.get('checked_at'): st.caption('Checked: ' + contact['checked_at'])
    if contact.get('notes'): st.caption(contact['notes'])
    st.caption('No founder addresses stored in the public demo; no founder emails sent.')
    if st.button('Check company email domain (MX)'):
        st.json(check_domain(m['domain'])); st.caption('Domain routing only; does not establish any individual mailbox.')
    if st.button('Generate personalised draft',type='primary'):
        with st.spinner('Generating reviewable outreach...'):
            draft, mode = generate_draft(s.profile,m)
        s.draft=draft; s.mode=mode; s.selected_match=m; s.draft_id=None; s.draft_rev+=1
        st.success('Draft ready. Open Review and send.')

elif page == '4 · Review and send':
    st.header('Review and send')
    if s.draft is None or not s.uid: st.info('Generate a draft from Founder profile first.'); st.stop()
    st.write('Intended founder:',s.selected_match['founder_name']); st.caption(s.mode)
    st.warning('TEST ONLY: no actual founder recipient is used. Verify every statement and send to your own inbox.')
    if s.draft_id is None:
        with st.form(f'draft_{s.draft_rev}'):
            subject=st.text_input('Subject',s.draft.subject,max_chars=180)
            body=st.text_area('Email body',s.draft.body,height=250,max_chars=3000)
            review=st.checkbox('I checked the facts, reviewed and approved this draft for test delivery.')
            action=st.form_submit_button('Save reviewed draft',type='primary')
        if action:
            if not review: st.warning('Review and confirm before saving.')
            else:
                try:
                    draft=Draft(subject=subject.strip(),body=body.strip())
                    if '\r' in draft.subject or '\n' in draft.subject: raise ValueError('Invalid subject.')
                    s.draft_id=save_draft(s.uid,s.selected_match['founder_id'],draft,s.selected_match['match_evidence'],s.mode)
                    s.draft=draft; st.rerun()
                except Exception: st.error('Draft not saved. Check subject, body and database.')
    else:
        st.write('Saved subject:',s.draft.subject); st.text(s.draft.body)
        st.write('Test recipient:',os.getenv('TEST_EMAIL') or 'Not configured')
        if st.button('Send approved test email to myself',type='primary'):
            did=s.draft_id
            try:
                approve_draft(did,s.uid)
            except Exception: st.error('Draft cannot be approved (already processed or database unavailable).'); st.stop()
            try:
                recipient,mid=send_test(s.draft)
            except Exception as e:
                try: finish_draft(did,s.uid,error=f'{type(e).__name__}: send failed or uncertain; check inbox before retrying.')
                except Exception: st.error('Could not save send status; check database and inbox before retrying.')
                st.error('Test delivery failed or is uncertain. Check SMTP settings and inbox before creating a new draft.')
            else:
                try:
                    finish_draft(did,s.uid,recipient=recipient,message_id=mid)
                    st.success('SMTP accepted the test message. Confirm actual arrival in your inbox.')
                except Exception: st.error('SMTP accepted the message, but status update failed. Check inbox; do not resend automatically.')
    if st.button('Return to create another draft'):
        s.draft=None; s.draft_id=None; st.rerun()

else:
    st.header('Outreach tracker')
    if not s.uid: st.info('Save or load a profile first.'); st.stop()
    try: records=history(s.uid)
    except Exception: st.error('Unable to read history. Check database.'); st.stop()
    if not records: st.info('No drafts yet.')
    else:
        st.dataframe([{k:r[k] for k in ['id','founder','company','subject','status','created_at','sent_at']} for r in records],hide_index=True,width="stretch")
        for r in records:
            with st.expander(f"#{r['id']} · {r['founder']} · {r['status']}"):
                st.write(r['subject']); st.text(r['body']); st.write('Actual recipient:',r['actual_recipient'] or 'None recorded')
                if r['error_message']: st.warning(r['error_message'])
                note=st.text_area('Follow-up / observed outcome',r['follow_up_notes'] or '',key=f"note{r['id']}")
                if st.button('Save note',key=f"save{r['id']}"):
                    try:
                        save_note(r['id'],s.uid,note)
                        st.success('Saved.')
                    except Exception:
                        st.error('Could not save note. Check database and reload history.')
