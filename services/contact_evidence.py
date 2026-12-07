"""Record actual contact research outcomes; never send mail or store addresses.
Manual provider observations are separate from DNS. One row per founder in the
sample, not a complete historical ledger. Use on a local single-user demo.
"""
import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'data' / 'contact_evidence.csv'
FIELDS = ['founder_id', 'discovery', 'mailbox_status', 'source_url', 'provider', 'checked_at', 'notes']
DISCOVERY = ('publicly_listed', 'ambiguous', 'provider_found', 'not_found', 'not_attempted')
STATUSES = ('not_checked', 'valid', 'invalid', 'catch_all', 'unknown')


def read_evidence(path=PATH):
    with Path(path).open(encoding='utf-8', newline='') as f:
        return {r['founder_id']: r for r in csv.DictReader(f)}


def record(founder_id, discovery, mailbox_status, source_url, provider, notes='', path=PATH):
    if discovery not in DISCOVERY or mailbox_status not in STATUSES:
        raise ValueError('Invalid discovery or mailbox status')
    if discovery in ('not_found', 'not_attempted', 'ambiguous') and mailbox_status not in ('not_checked', 'unknown'):
        raise ValueError('Cannot assert a mailbox verdict without an identified address')
    if mailbox_status != 'not_checked' and provider != 'Hunter':
        raise ValueError('Record a provider mailbox observation only after using Hunter')
    u = urlsplit(source_url)
    if u.scheme != 'https' or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError('Use a public HTTPS source or provider landing page, without query parameters')
    if '@' in notes or '@' in source_url or '@' in provider:
        raise ValueError('Do not store email addresses or private links in this report')
    path = Path(path)
    rows = read_evidence(path)
    if founder_id not in rows:
        raise ValueError('Unknown founder ID')
    rows[founder_id] = dict(founder_id=founder_id, discovery=discovery, mailbox_status=mailbox_status,
        source_url=source_url, provider=provider, checked_at=datetime.now(timezone.utc).isoformat(timespec='seconds'), notes=notes)
    tmp = path.with_suffix('.tmp')
    with tmp.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader(); writer.writerows(rows.values())
    tmp.replace(path)


def summary(rows):
    items = list(rows.values())
    attempted = [r for r in items if r['discovery'] != 'not_attempted']
    found = [r for r in attempted if r['discovery'] in ('publicly_listed','provider_found')]
    checked = [r for r in found if r['mailbox_status'] != 'not_checked']
    return {'sample':len(items), 'attempted':len(attempted), 'identified':len(found),
            'mailbox_checked':len(checked), 'provider_valid':sum(r['mailbox_status']=='valid' for r in checked),
            'catch_all':sum(r['mailbox_status']=='catch_all' for r in checked),
            'invalid':sum(r['mailbox_status']=='invalid' for r in checked),
            'unknown':sum(r['mailbox_status']=='unknown' for r in checked)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record', metavar='FOUNDER_ID')
    p.add_argument('--discovery', choices=DISCOVERY)
    p.add_argument('--status', choices=STATUSES)
    p.add_argument('--source', default='https://hunter.io/email-finder')
    p.add_argument('--provider', default='Hunter')
    p.add_argument('--notes', default='')
    args=p.parse_args()
    if args.record:
        if not args.discovery or not args.status: p.error('--record requires --discovery and --status')
        record(args.record,args.discovery,args.status,args.source,args.provider,args.notes)
    rows=read_evidence()
    for r in rows.values(): print(f"{r['founder_id']:24} {r['discovery']:17} {r['mailbox_status']}")
    print('\nSample counts:',summary(rows))
    print('Provider verdicts are observations, not guaranteed inbox delivery. No emails sent.')

if __name__ == '__main__': main()
