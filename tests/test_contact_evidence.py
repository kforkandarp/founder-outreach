import csv
import pytest
from services.contact_evidence import record, read_evidence, summary, FIELDS

@pytest.fixture
def report(tmp_path):
    p=tmp_path/'report.csv'
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader()
        w.writerow(dict(founder_id='demo',discovery='not_attempted',mailbox_status='not_checked'))
    return p

def test_record_and_summary(report):
    record('demo','provider_found','valid','https://hunter.io/email-finder','Hunter',path=report)
    assert summary(read_evidence(report))['provider_valid']==1
    assert summary(read_evidence(report))['mailbox_checked']==1

def test_public_discovery_is_not_mailbox_verification(report):
    record('demo','publicly_listed','not_checked','https://example.org/team','official team page',path=report)
    assert summary(read_evidence(report))['identified']==1
    assert summary(read_evidence(report))['provider_valid']==0

def test_ambiguous_cannot_be_valid(report):
    with pytest.raises(ValueError): record('demo','ambiguous','valid','https://hunter.io/email-finder','Hunter',path=report)

def test_no_address_in_notes(report):
    with pytest.raises(ValueError): record('demo','provider_found','valid','https://hunter.io/email-finder','Hunter','test@example.com',path=report)

def test_unknown_founder_rejected(report):
    with pytest.raises(ValueError): record('missing','provider_found','valid','https://hunter.io/email-finder','Hunter',path=report)
