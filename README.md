# Founder Outreach

A local, review-first AI outreach assistant for discovering relevant founders at Indian startups and scaleups. Built for the Proofr founding full-stack internship assignment.

## Demo walkthrough

[Watch the 5-minute product demonstration on Loom](https://www.loom.com/share/2d2e43e3bb0d4231aa80a24c34a53a55)

The walkthrough covers resume extraction, semantic founder matching, personalised email generation, test email delivery, outreach tracking, and the key architectural decisions behind the application.

## What it does

- Upload a text-based resume, review extracted skills, experience, education and projects, and save a profile.
- Rank founders from a curated database of 8 companies and 13 founders using local semantic embeddings and documented background evidence.
- Inspect founder biographies, source links, matching reasons and recorded email-discovery observations.
- Generate and edit a personalised draft using a local LLM. Send an approved **test message only to your own mailbox**.
- Track drafts, test-send status and manual follow-up notes in PostgreSQL.

## Run locally (Windows PowerShell)

**Prerequisites**

- Python 3.12 (tested on Windows) and Git.
- Docker Desktop installed and running.
- Ollama installed and running.
- Internet access for initial dependency/model downloads and optional DNS/SMTP operations.
- No paid LLM API is used.

Clone this repository using its GitHub clone URL and open the repository root in a terminal. Then run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Start a fresh local PostgreSQL database (skip this if the named container already exists; use `docker start founder-outreach-db` instead):

```powershell
docker run --name founder-outreach-db `
  -e POSTGRES_USER=outreach `
  -e POSTGRES_PASSWORD=outreach_dev_password `
  -e POSTGRES_DB=founder_outreach `
  -p 127.0.0.1:5433:5432 `
  -v founder-outreach-data:/var/lib/postgresql/data `
  -d postgres:16
docker exec founder-outreach-db pg_isready -U outreach -d founder_outreach
```

The example configuration already matches this fresh container. Verify these local development values in `.env` (match the actual container credentials if reusing one; do not overwrite existing SMTP credentials):

```dotenv
DB_HOST=127.0.0.1
DB_PORT=5433
DB_NAME=founder_outreach
DB_USER=outreach
DB_PASSWORD=outreach_dev_password
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b-instruct
OLLAMA_EMBED_MODEL=nomic-embed-text
```

```powershell
ollama pull nomic-embed-text
ollama pull qwen2.5:3b-instruct
python -m database.init_db
python -m pipelines.ingest
python -m pytest -q
python -m services.semantic_matching
python -m streamlit run main.py --server.address 127.0.0.1
```

Open http://localhost:8501.

- **Local access:** `.streamlit/config.toml` binds the app to loopback and limits uploads to 5 MB. There is no hosted demo; do not expose this unauthenticated prototype on a public or LAN interface.
- **Try without a resume:** the semantic CLI uses a synthetic candidate, or create a sample profile manually in the UI.
- **Database persistence:** seed ingestion is safe to rerun for existing IDs. Do not remove the Docker volume unless you intend to discard its database.

### Optional actual test delivery

Configure the following in `.env`, not `.env.example`, using a Gmail account you own with 2-Step Verification and an app password (if supported by your account):

```dotenv
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_own_email@gmail.com
SMTP_PASSWORD=your_app_password
TEST_EMAIL=your_own_email@gmail.com
```

1. Restart Streamlit after changing settings.
2. Load or create a confirmed profile, rank contacts and select a founder.
3. Generate/edit a draft, approve it, save it and send it to yourself.
4. Confirm arrival manually and inspect the Outreach tracker.

**Delivery safeguards and limitations**

- The sender and test recipient must be identical; the actual subject is prefixed with `[TEST]`.
- No founder should receive a message.
- Without SMTP credentials, draft generation and the rest of the demo remain available.
- If you refresh after saving an unsent draft, it remains in history, but you must generate a new draft to send.

### Reproduce contact experiment and ranking

```powershell
python -m services.email_check
python -m services.contact_evidence
python -m services.semantic_matching --all-founders  # top five without company diversity
```

- **Saved profile:** add `--profile-id` followed by its actual numeric ID to the semantic CLI. A fresh database does not contain previous profiles or outreach history.
- **Sensitivity check:** use `--floor 0.55`; the application uses 0.45 provisionally. Scores are heuristic relevance points, not probabilities.
- **Contact report:** contains manually recorded provider observations, not live mailbox checks. See [the contact experiment](docs/founder_contact_experiment.md) for method, sample results, costs and limitations.

## Architecture

```mermaid
flowchart TD
    PDF[Text-based resume] --> Extract[PDFplumber and local Qwen]
    Extract --> Review[Validate and confirm profile]
    Review --> DB[(PostgreSQL)]
    CSV[Curated startup and founder CSVs] --> ETL[Validated UPSERT pipeline]
    ETL --> DB
    DB --> Rank[Nomic embeddings and weighted cosine ranking]
    Rank --> Contact[Founder evidence and source links]
    Contact --> Draft[Qwen draft or labelled Jinja2 fallback]
    Draft --> Approve[Human review and approval]
    Approve --> SMTP[SMTP test delivery to self]
    SMTP --> DB
    DB --> Track[Outreach tracker]
```

- **Streamlit:** interactive UI.
- **Python services:** extraction, inference, ranking, contact observations and delivery.
- **PostgreSQL 16:** profiles, founders, companies and outreach history.
- **JSONB:** flexible background attributes and match evidence.
- **Data preparation:** populate the database before profile ranking.
- **Infrastructure:** no crawler, vector database or paid inference service required.

## Scope and limitations

- **Deployment:** single-user local prototype, not a secure multi-user deployment.
- **Resume input:** text-based PDFs only; no OCR.
- **Dataset:** small curated sample, not a comprehensive startup directory. No hiring-status prediction.
- **Email verification:** MX records do not prove mailbox existence. Provider-valid results are estimates, and catch-all results remain uncertain.
- **Hunter integration:** manual experiment using the free web interface, not an integrated API.
- **Matching and generation:** semantic false positives and LLM wording errors remain possible; human confirmation is mandatory.
- **Outreach:** no inbox synchronisation or actual founder delivery.
- **Model licensing:** Qwen 2.5 3B is free to use within the terms of the [Qwen Research License](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE); it is not an unrestricted commercial open-source model. Review the licence before commercial use.

### Supporting documentation

- [Data sourcing and ingestion](docs/data_sourcing.md)
- [Matching and outreach](docs/resume_matching.md)
- [Evaluation](docs/final_quality.md)
- [Contact experiment](docs/founder_contact_experiment.md)

**Privacy:** never commit `.env`, app passwords, raw resumes, database dumps or private outreach evidence.

## Testing and publication

- Run `python -m pytest -q` to execute 31 isolated tests using mocked model responses/vectors and SMTP where applicable.
- These are not live integration tests; use the setup steps above to verify PostgreSQL, Ollama, the UI and test delivery locally.
- Before committing, run `git check-ignore -v .env uploads/resume.pdf .venv/` and inspect `git diff --cached --name-only`.
- `.env.example` is intentionally public and contains only local development defaults and blank SMTP fields.
- Never publish private candidate profiles, outreach database exports or real credentials.
