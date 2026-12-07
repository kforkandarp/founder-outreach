"""Exercise active safety/fallback paths without network calls."""
from unittest.mock import MagicMock
from types import SimpleNamespace

from services import email_check, outreach_service, profile_ai
from services.local_ai import AIUnavailable


def test_smtp_self_delivery_uses_tls_and_test_subject(monkeypatch):
    monkeypatch.setenv('SMTP_USER', 'self@example.com')
    monkeypatch.setenv('TEST_EMAIL', 'self@example.com')
    monkeypatch.setenv('SMTP_PASSWORD', 'fake-test-password')
    smtp = MagicMock()
    server = smtp.return_value.__enter__.return_value
    server.send_message.return_value = {}
    monkeypatch.setattr(outreach_service.smtplib, 'SMTP', smtp)
    recipient, message_id = outreach_service.send_test(outreach_service.Draft(subject='Hello', body='Test message'))
    server.starttls.assert_called_once()
    server.login.assert_called_once_with('self@example.com', 'fake-test-password')
    args, kwargs = server.send_message.call_args
    assert args[0]['Subject'] == '[TEST] Hello'
    assert kwargs == {'from_addr': 'self@example.com', 'to_addrs': ['self@example.com']}
    assert recipient == 'self@example.com' and message_id == args[0]['Message-ID']


def test_dns_mx_does_not_verify_individual_mailbox(monkeypatch):
    monkeypatch.setattr(email_check.dns.resolver, 'resolve', lambda *a, **k: [SimpleNamespace(preference=10, exchange='mail.example.com.')])
    assert email_check.check_domain('example.com') == {'status':'mx_present','records':[(10,'mail.example.com.')],'mailbox':'unknown'}


def test_dns_null_mx(monkeypatch):
    monkeypatch.setattr(email_check.dns.resolver, 'resolve', lambda *a, **k: [SimpleNamespace(preference=0, exchange='.')])
    assert email_check.check_domain('example.com')['status'] == 'null_mx'


def test_profile_fallback_when_local_model_unavailable(monkeypatch):
    monkeypatch.setattr(profile_ai, 'extract_pdf_text', lambda _: 'Example Candidate\nSkills\nPython, SQL, ExampleTool\nEducation\nExample University')
    def offline(*args):
        raise AIUnavailable('offline')
    monkeypatch.setattr(profile_ai, 'generate_json', offline)
    profile, mode = profile_ai.extract_profile(None)
    assert {'Python','SQL','ExampleTool'} <= set(profile.skills)
    assert profile.education == ['Example University']
    assert mode.startswith('Rules fallback:')
