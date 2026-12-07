# Candidate extraction, ranking and outreach

## Profile
- **Input:** PDFplumber extracts text from text-based PDFs (up to 5 MB in the UI, 20 pages); no OCR.
- **AI suggestions:** Qwen 2.5 3B Instruct provides structured suggestions via local Ollama.
- **Source preservation:** deterministic section extraction preserves source education, experience and project lines where available.
- **Skills:** skill vocabulary and list formatting are extraction aids, not semantic matching rules. Existing selected skills and new additions are merged and deduplicated.
- **Validation:** Pydantic validates data shape. Neither parsing nor schema validation guarantees factual accuracy; unknown employer identities require manual confirmation.
- **Confirmation:** user confirmation is required before saving and ranking.
- **Privacy:** the app stores structured profile data, not raw PDFs; the source resume may contain personal data and is passed to the local model during extraction.

### Profile persistence

- Profiles use numeric IDs, not unique names.
- A saved ID in the local URL restores the confirmed profile after a refresh.
- Unsaved changes and generated recommendations are not restored.
- Start a new profile for another candidate.
- This is not authentication or multi-user access control.

## Matching
### Semantic evidence

- The active ranker is `services/semantic_matching.py`; the old manually encoded ranking module is removed.
- Nomic Embed Text returns 768-dimensional embeddings in the local test.
- The ranker uses retrieval prefixes, batches unique texts and compares candidate skills, goals and reconstructed project bullets with company product tags, industry/description and individual founder expertise.
- For project comparison, the source tag includes its company description.
- It greedily selects up to two distinct candidate/source pairs within each dimension.
- For each pair, contribution = `max(0, (cosine - floor) / (1 - floor))`. Contributions are averaged over up to two available slots, including zero for unfilled slots.

### Scoring weights

| Dimension | Max points |
|---|---:|
| Company product alignment | 25 |
| Individual founder expertise | 10 |
| Career and industry alignment | 25 |
| Exact confirmed institution or employer overlap | 20 |
| Project relevance | 15 |
| Location preference | 5 |

- **Technical alignment:** the UI combines the first two dimensions (35 points).
- **Missing evidence:** earns zero; a shared institution or employer earns the 20-point component once.
- **Location:** uses phrase matching over pipe-separated preferences, not a hiring or remote-work guarantee.
- **Threshold:** the default floor of 0.45 is provisional; scores are not probabilities.
- **Model failure:** no rule-based ranker silently replaces an unavailable embedding model.
- **Evidence overlap:** related evidence can still overlap across dimensions. See [evaluation](final_quality.md).

### Result presentation

- The default display selects one founder per company.
- The unrestricted view shows up to ten, with all ranked founders selectable on the profile page.
- The CLI defaults to five diverse results and supports `--all-founders` (top five unrestricted) and `--floor`.

## Draft and test delivery
### Draft generation

- Qwen receives confirmed candidate data, source-backed founder/company context and potential matching evidence.
- It generates only a first-person pitch; the application constructs a neutral subject, greeting, introduction, call to action and signature.
- Obvious role reversals or seniority overclaims trigger the labelled Jinja2 fallback.
- Prompt and format checks are not factual guarantees. Users review, edit and approve the draft.

### Test delivery and tracking

- SMTP uses STARTTLS, authentication, an identical configured sender/test recipient and a `[TEST]` subject.
- A database status change claims the draft before sending; no automatic retry.
- SMTP acceptance is not proof of inbox arrival. A crash between SMTP acceptance and database update can leave an uncertain approved record; reconcile manually instead of resending.
- The tracker stores status, timestamps, matching evidence and manual notes; no inbox sync, automated external sending or resume attachments.
- Saved drafts remain visible in history, but an unsent draft cannot currently be reopened for delivery after a refresh.
