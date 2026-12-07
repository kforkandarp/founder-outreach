# Candidate extraction, ranking and outreach

## Profile
PDFplumber extracts text from text-based PDFs (up to 5 MB in the UI, 20 pages); no OCR. Qwen 2.5 3B Instruct provides structured suggestions via local Ollama. Deterministic section extraction preserves source education, experience and project lines where available. Skill vocabulary and list formatting are extraction aids, not semantic matching rules. Existing selected skills and new additions are merged and deduplicated, and Pydantic validates data shape. Neither parsing nor schema validation guarantees factual accuracy. Unknown employer identities require manual confirmation. User confirmation is required before saving and ranking. The app stores structured profile data, not raw PDFs; the source resume may contain personal data and is passed to the local model during extraction.

Profiles use numeric IDs, not unique names. A saved ID in the local URL restores the confirmed profile after a refresh. Unsaved changes and generated recommendations are not restored. Start a new profile for another candidate. This is not authentication or multi-user access control.

## Matching
The active ranker is `services/semantic_matching.py`; the old manually encoded ranking module is removed. Nomic Embed Text returns 768-dimensional embeddings in the local test. The ranker uses retrieval prefixes, batches unique texts, and compares candidate skills, goals and reconstructed project bullets with company product tags, industry/description and individual founder expertise. For project comparison, the source tag includes its company description. It greedily selects up to two distinct candidate/source pairs within each dimension. For each pair, contribution = max(0, (cosine - floor) / (1 - floor)); contributions are averaged over up to two available slots, including zero for unfilled slots.

| Dimension | Max points |
|---|---:|
| Company product alignment | 25 |
| Individual founder expertise | 10 |
| Career and industry alignment | 25 |
| Exact confirmed institution or employer overlap | 20 |
| Project relevance | 15 |
| Location preference | 5 |

The UI combines the first two dimensions as technical alignment (35 points). Missing evidence earns zero; a shared institution or employer earns the 20-point component once. Location uses phrase matching over pipe-separated preferences, not a hiring or remote-work guarantee. The default floor of 0.45 is provisional, and scores are not probabilities. No rule-based ranker silently replaces an unavailable embedding model. The default display selects one founder per company; the unrestricted view shows up to ten, with all ranked founders selectable on the profile page. The CLI defaults to five diverse results and supports `--all-founders` (top five unrestricted) and `--floor`. Related evidence can still overlap across dimensions. See [evaluation](final_quality.md).

## Draft and test delivery
Qwen receives confirmed candidate data and source-backed founder/company context plus potential matching evidence. It generates only a first-person pitch; the application constructs a neutral subject, greeting, introduction, call to action and signature. Obvious role reversals or seniority overclaims trigger the labelled Jinja2 fallback. Prompt and format checks are not factual guarantees. Users review, edit and approve the draft.

SMTP uses STARTTLS, authentication, an identical configured sender/test recipient and a `[TEST]` subject. A database status change claims the draft before sending; no automatic retry. SMTP acceptance is not proof of inbox arrival. A crash between SMTP acceptance and database update can leave an uncertain approved record; reconcile manually instead of resending. The tracker stores status, timestamps, matching evidence and manual notes; no inbox sync, automated external sending or resume attachments. Saved drafts remain visible in history, but an unsent draft cannot currently be reopened for delivery after a refresh.
