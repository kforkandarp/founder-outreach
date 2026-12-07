# Data sourcing and ingestion

The curated sample contains 8 startups/scaleups with Indian operations or India-based roles and 13 founders. The initial sample was researched on 6 December 2026; seven biographies were enriched and one founder added on 7 December. The selection reflects interests in data engineering, AI, developer infrastructure and applied ML. Research was AI-assisted using public company pages and published secondary sources, not an automated crawler. Not all companies are headquartered in India or early-stage. Each CSV retains source URLs and research dates; startup location evidence has a separate URL. Product tags and expertise tags are editorial summaries, not verified certifications, job openings or internal technology stacks. Missing details mean unknown. Review source accuracy and reuse terms; biographies and roles can change.

`pipelines.ingest` validates CSV fields with Pydantic, enforces unique identifiers and startup references, and upserts both tables in one transaction. Re-running updates existing IDs without deleting records, overwriting candidate profiles or outreach history. Flexible background and details use JSONB. Founder mailbox observations are separate in `data/contact_evidence.csv`; the fresh-install schema does not store unused individual email fields. Older local databases can retain their unused legacy columns without affecting execution.

## Supporting sources for enriched records
- Hevo / Manish: https://yourstory.com/author/manishjethani (prior venture and origin of Hevo); https://www.sramanamitra.com/2022/04/12/from-developer-to-serial-entrepreneur-hevo-data-ceo-manish-jethani-part-1/ (developer and enterprise software career); https://hevodata.com/team/ (role). Expertise tags are a conservative editorial summary of the published history, not claimed certifications.
- Atlan / Prukalpa: https://atlan.com/context-and-chaos/experts/prukalpa-sankar/ (role, SocialCops, expertise).
- Acceldata / Rohit: https://www.acceldata.io/newsroom/acceldata-raises-8-million-series-a (Hortonworks and data management); https://engineering.acceldata.io/our-team/ (role).
- Acceldata / Ashwin: https://engineering.acceldata.io/engineering-podcasts/ (architecture, skills, previous organisations).
- Acceldata / Raghu: https://www.acceldata.io/blog/raghu-mitra-co-founder-director-of-engineering-acceldata (past roles and Metron); https://engineering.acceldata.io/engineering-podcasts/ (Raghu Mitra / Kandikonda identity and current role).
- SigNoz / Pranay and Ankit: https://signoz.io/about-us/ (roles, interests and background; Ankit's interests are described as such rather than proven proficiency).
- ToolJet / Navaneeth: https://blog.tooljet.com/introducing-tooljet/ (launch and technical product focus).

See the two seed CSVs for source links for all other records. Contact experiment: [method and results](founder_contact_experiment.md).
