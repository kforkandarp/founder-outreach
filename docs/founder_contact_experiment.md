# Founder contact discovery and verification

Dataset provenance: [data sourcing](data_sourcing.md).

## Repeatable experiment
`data/contact_evidence.csv` tracks one latest observation per founder. It contains IDs, discovery status, provider verdict, source URL, date, notes; no addresses or credentials. The UI shows the evidence independently from company MX checks. The CSV is not a mailbox directory or an immutable event log. No actual founder send is permitted. The app's SMTP test path is unchanged.

Initial public-source observations (before Hunter): SigNoz CEO had a consistently listed professional contact; the CTO’s obfuscated and parenthetical contact strings conflicted. Subsequent Hunter lookups produced the current recorded observations below; neither catch-all mailbox is conclusively verified. Founders without a current attempt are marked not attempted, not not found. No guesses, SMTP RCPT probes, bulk scraping or actual sends. Domain MX only establishes routing configuration, never mailbox identity or reachability.

Run `python -m services.email_check` for actual DNS checks on the eight company domains. Run `python -m services.contact_evidence` for current counts. In Hunter's free web UI, try a small sample: Pranay Prateek, Ankit Nayan, Manish Jethani, Ashwin Rajeeva, Prukalpa Sankar. For each, use official team page or name+company domain in Email Finder, inspect returned status, and where needed use Email Verifier. Record the provider verdict only as observed. No need to connect Gmail to Hunter. Don't email anybody. Respect provider terms; avoid publishing addresses, account screenshots or credentials. Example command (placeholder verdict, not a real result): `python -m services.contact_evidence --record signoz-pranay --discovery publicly_listed --status valid --source https://signoz.io/about-us/` only if Hunter actually returns valid for the same address. For a provider-found address use `provider_found`; if no result use `not_found --status not_checked`; if provider cannot determine a verdict use `unknown` or `catch_all` as appropriate. If sources conflict and cannot be resolved, retain `ambiguous --status not_checked`. Record unsuccessful attempts too. Valid is a provider's estimate, not evidence of delivery or guaranteed ownership. No raw email addresses need to be collected in the repository; keep any provider-returned addresses in the provider UI. Results can be disclosed as aggregate statuses.

## Cost estimate (not actual expenditure)
Hunter Free: 50 monthly credits. All-in-one Finder: one credit per successful result, verification included; standalone Verifier: 0.5 per conclusive check. For 1,000 successful finds, 1,000 credits; optional separate rechecks would take up to 500 additional credits (may not be charged for repeats in billing period). Starter 2,000 monthly credits at $49/month on monthly billing, sufficient for either scenario. Budget $49/1,000 targets ($0.049 each) if one month's plan covers the batch, not a guarantee of 1,000 valid addresses. If only 600 are valid, effective subscription cost is $49/600 = $0.082 per valid result, excluding labour, taxes and retries. Actual sample should report discovered/attempted, provider-checked, valid/checked, and ambiguous/not-found counts. Small sample does not support a reliable coverage forecast. No paid plan or API key needed for the assignment.
Sources: https://hunter.io/pricing ; https://help.hunter.io/en/articles/6001212-hunter-all-in-one-outreach-plans ; https://help.hunter.io/en/articles/15921145-faqs-about-finding-emails-in-hunter ; https://help.hunter.io/en/articles/15899247-email-verification-faqs (accessed 2026-12-07).

## Observed results — 7 December 2026

Manual free Hunter Email Finder lookups: 5 attempted out of 13 founders, 5 returned addresses, 2 provider-valid, 3 catch-all, 0 invalid, 0 unknown. The remaining 8 were not attempted. All 8 company domains had MX records in the local DNS check. The five provider verdicts are recorded in the included `data/contact_evidence.csv`. No actual founder email was sent. These five selected cases do not establish population-wide coverage. Actual provider expenditure: $0. No API integration was implemented.

| Founder ID | Finder outcome | Provider verdict |
|---|---|---|
| hevo-manish | provider_found | valid |
| acceldata-ashwin | provider_found | valid |
| signoz-pranay | provider_found | catch_all |
| signoz-ankit | provider_found | catch_all |
| atlan-prukalpa | provider_found | catch_all |

## Validation
Live PostgreSQL ingestion, DNS checks and the contact report were exercised locally during development. The module records manual provider observations rather than independently verifying mailboxes.
