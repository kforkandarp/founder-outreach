# Final quality changes and evaluation limits

## Matching: observed problems

- Short-phrase Nomic evaluation with task prefixes correctly ordered three of four chosen relevant/less-relevant pairs. Only one of four relevant pairs exceeded 0.45.
- A SQL/React relationship scored about 0.55 in the synthetic end-to-end ranking.
- After enrichment, an isolated authorization-layer fragment scored about 0.47 against ETL.
- These are qualitative diagnostic observations, not a representative benchmark.

## Matching: final changes

- Reconstruct wrapped project bullets with their title.
- Include documented company product descriptions in project-tag embeddings.
- Select distinct evidence pairs within each dimension.
- Preserve the stored candidate profile unchanged.
- These changes address input and repeated-evidence problems but cannot guarantee semantic correctness.
- The 0.45 floor remains provisional: no threshold separates all the observed short-phrase pairs. Run `python -m services.semantic_matching --profile-id <id> --floor 0.55` for a stricter sensitivity check without changing the app default.
- Do not claim calibration from this tiny sample. Scores are relevance points, not percentages of suitability.

## Recommendation diversity

- Default discovery: five distinct companies when available.
- Checkbox: top ten unrestricted founders; the founder page retains all ranked contacts.
- CLI: diverse results by default; `--all-founders` shows the top five without a company restriction.
- Diversity is a presentation policy, not AI inference or proof of higher relevance.

## Email quality

- Neutral email subject; the model is instructed to avoid unsupported seniority, professional specialisation and hiring claims.
- Obvious self-description overclaims trigger the labelled template fallback. These checks do not detect every hallucination.
- User review remains mandatory; test-only delivery is unchanged.

## Profile persistence

- Confirmed profiles are restored by a profile ID in the local URL after refresh.
- No unique-name constraint or automatic deletion; two records may legitimately have the same name.
- Start a new profile explicitly for a different candidate.
- This is a single-user local app, not authentication or access control.
- Unsaved edits and recommendations need to be recreated after refresh.

## Testing boundaries

- The obsolete baseline ranker is removed.
- Mock-vector tests exercise ranking mechanics, not real semantic accuracy.
- Live testing before cleanup demonstrated extraction on two resumes, saved profile retrieval, contextual ranking and revised draft generation.
- SMTP self-delivery and history were demonstrated before the final quality changes.
- The cleaned version requires a final local smoke test.

## Observed live sensitivity test (7 December 2026)

Same confirmed candidate, diversified top five.

| Company | Floor 0.45 | Floor 0.55 |
|---|---:|---:|
| Acceldata | 39.82 | 30.89 |
| Atlan | 32.75 | 22.26 |
| Decentro | 31.18 | 21.59 |
| Hevo Data | 31.13 | 20.42 |
| Sarvam AI | 29.00 | 18.18 |

- The ordering was unchanged.
- The higher floor removed some weak signals, but restaurant data modelling still matched financial data (0.63).
- Earlier isolated project-fragment-to-ETL evidence no longer appeared in the shown results.
- Keep 0.45 provisional; this is one profile, not a benchmark.
- No contextual LLM reranker was implemented.

## Final repository cleanup

- Removed a redundant terminal demo, an unused parser wrapper, redundant tests and a discarded generated subject.
- Preserved the active fallback and semantic CLI.
- Fresh installs omit unused founder email columns; no destructive migration is needed for existing databases.
- The cleaned suite passed 31 tests in the audit environment; DNS and SMTP tests are mocked.
- Live database, Ollama and browser smoke tests remain local checks.
