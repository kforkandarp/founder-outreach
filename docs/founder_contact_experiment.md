# Founder contact discovery and verification

Dataset provenance: [data sourcing](data_sourcing.md).

## Repeatable experiment
### Evidence storage

- `data/contact_evidence.csv` tracks one latest observation per founder: IDs, discovery status, provider verdict, source URL, date and notes; no addresses or credentials.
- The UI shows the evidence independently from company MX checks.
- The CSV is not a mailbox directory or an immutable event log.
- No actual founder send is permitted. The app's SMTP test path is unchanged.

### Initial observations and verification limits

- Before Hunter, the SigNoz CEO had a consistently listed professional contact; the CTO’s obfuscated and parenthetical contact strings conflicted.
- Subsequent Hunter lookups produced the current observations below; neither catch-all mailbox from those initial cases is conclusively verified.
- Founders without a current attempt are marked not attempted, not not found.
- Domain MX only establishes routing configuration, never mailbox identity or reachability.
- No guesses, SMTP RCPT probes, bulk scraping or actual sends.

### Reproduce the experiment

1. Run `python -m services.email_check` for actual DNS checks on the eight company domains.
2. Run `python -m services.contact_evidence` for current counts.
3. In Hunter's free web UI, try the small sample: Pranay Prateek, Ankit Nayan, Manish Jethani, Ashwin Rajeeva and Prukalpa Sankar. Use the official team page or name+company domain in Email Finder, inspect returned status and where needed use Email Verifier.
4. Record the provider verdict only as observed. No need to connect Gmail to Hunter.

### Recording observations

Example command (placeholder verdict, not a real result; use only if Hunter actually returns valid for the same address):

```powershell
python -m services.contact_evidence --record signoz-pranay --discovery publicly_listed --status valid --source https://signoz.io/about-us/
```

- Provider-found address: `provider_found`.
- No result: `not_found --status not_checked`.
- Provider cannot determine a verdict: `unknown` or `catch_all` as appropriate.
- Unresolved conflicting sources: `ambiguous --status not_checked`.
- Record unsuccessful attempts too. Valid is a provider estimate, not evidence of delivery or guaranteed ownership.
- Respect provider terms; do not email anybody. Avoid publishing addresses, account screenshots or credentials. Keep provider-returned addresses in the provider UI; disclose aggregate statuses.

## Cost estimate (not actual expenditure)
| Item | Cost or credit allowance |
|---|---:|
| Hunter Free | 50 monthly credits |
| All-in-one Finder | 1 credit per successful result, verification included |
| Standalone Verifier | 0.5 credits per conclusive check |
| 1,000 successful finds | 1,000 credits |
| Optional separate rechecks | Up to 500 additional credits |
| Starter plan (monthly billing) | 2,000 monthly credits at $49/month |

- Repeat checks may not be charged again in the same billing period.
- The Starter allowance is sufficient for either scenario. Budget $49 per 1,000 targets ($0.049 each) if one month's plan covers the batch, not a guarantee of 1,000 valid addresses.
- If only 600 are valid, effective subscription cost is $49/600 = $0.082 per valid result, excluding labour, taxes and retries.
- Actual sample should report discovered/attempted, provider-checked, valid/checked, and ambiguous/not-found counts. A small sample does not support a reliable coverage forecast.
- No paid plan or API key needed for the assignment.

Sources (accessed 2026-12-07):

- https://hunter.io/pricing
- https://help.hunter.io/en/articles/6001212-hunter-all-in-one-outreach-plans
- https://help.hunter.io/en/articles/15921145-faqs-about-finding-emails-in-hunter
- https://help.hunter.io/en/articles/15899247-email-verification-faqs

## Observed results — 7 December 2026

| Metric | Result |
|---|---:|
| Attempted | 5 of 13 |
| Addresses returned | 5 |
| Provider-valid | 2 |
| Catch-all | 3 |
| Invalid | 0 |
| Unknown | 0 |
| Not attempted | 8 |
| Company domains with MX records (local DNS check) | 8/8 |
| Actual founder emails sent | 0 |
| Actual provider expenditure | $0 |

- Manual free Hunter Email Finder lookups; no API integration was implemented.
- The five verdicts are recorded in `data/contact_evidence.csv`.
- These five selected cases do not establish population-wide coverage.

| Founder ID | Finder outcome | Provider verdict |
|---|---|---|
| hevo-manish | provider_found | valid |
| acceldata-ashwin | provider_found | valid |
| signoz-pranay | provider_found | catch_all |
| signoz-ankit | provider_found | catch_all |
| atlan-prukalpa | provider_found | catch_all |

## Validation
- Live PostgreSQL ingestion, DNS checks and the contact report were exercised locally during development.
- The module records manual provider observations rather than independently verifying mailboxes.
