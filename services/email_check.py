"""Domain routing evidence only, never mailbox verification or SMTP probing."""
import dns.resolver


def check_domain(domain):
    try:
        records = dns.resolver.resolve(domain, 'MX', lifetime=5)
        values = sorted((int(r.preference), str(r.exchange)) for r in records)
        if values == [(0,'.')]: return {'status':'null_mx', 'records':values, 'mailbox':'unknown'}
        return {'status':'mx_present', 'records':values, 'mailbox':'unknown'}
    except dns.resolver.NXDOMAIN:
        return {'status':'domain_not_found','mailbox':'unknown'}
    except dns.resolver.NoAnswer:
        return {'status':'no_mx; implicit address fallback may apply','mailbox':'unknown'}
    except dns.exception.DNSException:
        return {'status':'dns_inconclusive','mailbox':'unknown'}

if __name__ == '__main__':
    from database.repository import get_founders
    import json
    for domain in sorted({r['domain'] for r in get_founders()}):
        print(domain, json.dumps(check_domain(domain)))
