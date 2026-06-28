import httpx
import asyncio
import hashlib
import os
import urllib.parse
from modules.headers import get_api_headers, get_headers

EMAIL_FORMATS = [
    '{first}.{last}@{domain}',
    '{first}{last}@{domain}',
    '{f}{last}@{domain}',
    '{first}@{domain}',
    '{last}@{domain}',
    '{first}_{last}@{domain}',
    '{last}.{first}@{domain}',
    '{first}{l}@{domain}',
    '{f}.{last}@{domain}',
    '{first}.{l}@{domain}',
    '{last}{first}@{domain}',
    '{last}_{first}@{domain}',
]

async def check_gravatar(client, email):
    result = {'service': 'Gravatar', 'found': False, 'data': {}}
    try:
        email_hash = hashlib.md5(email.strip().lower().encode()).hexdigest()
        r = await client.get(f'https://www.gravatar.com/{email_hash}.json',
                             headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            entry = d.get('entry', [{}])[0]
            result['found'] = True
            result['url'] = f'https://www.gravatar.com/{email_hash}'
            result['data'] = {
                'display_name': entry.get('displayName', ''),
                'profile_url': entry.get('profileUrl', ''),
                'avatar': f'https://www.gravatar.com/avatar/{email_hash}?s=200',
                'about_me': entry.get('aboutMe', '')[:300],
                'location': entry.get('currentLocation', ''),
                'linked_accounts': ', '.join([a.get('shortname','') for a in entry.get('accounts', [])]),
                'websites': ', '.join([u.get('value','') for u in entry.get('urls', [])]),
                'emails': ', '.join([e.get('value','') for e in entry.get('emails', [])]),
            }
    except Exception:
        pass
    return result

async def check_hibp(client, email):
    """HaveIBeenPwned — works without key for basic check, key for full breach list."""
    result = {'service': 'HaveIBeenPwned Breach Check', 'found': False, 'data': {}}
    api_key = os.environ.get('HIBP_API_KEY', '')
    try:
        headers = {**get_api_headers(), 'hibp-api-key': api_key} if api_key else get_api_headers()
        r = await client.get(
            f'https://haveibeenpwned.com/api/v3/breachedaccount/{urllib.parse.quote(email)}?truncateResponse=false',
            headers=headers, timeout=10
        )
        if r.status_code == 200:
            breaches = r.json()
            result['found'] = True
            result['data'] = {
                'breach_count': len(breaches),
                'breaches': ', '.join([b.get('Name','') for b in breaches[:15]]),
                'data_types_exposed': ', '.join(set(
                    dt for b in breaches for dt in b.get('DataClasses', [])
                ))[:300],
                'most_recent': max([b.get('BreachDate','') for b in breaches], default=''),
            }
        elif r.status_code == 404:
            result['data'] = {'note': '✅ No breaches found for this email address.'}
        elif r.status_code == 401:
            result['data'] = {
                'note': 'HIBP requires API key ($3.50/month). Set HIBP_API_KEY env variable.',
                'manual_url': f'https://haveibeenpwned.com/account/{urllib.parse.quote(email)}'
            }
            result['url'] = f'https://haveibeenpwned.com/account/{urllib.parse.quote(email)}'
    except Exception as e:
        result['data'] = {'note': f'Check manually: haveibeenpwned.com', 'error': str(e)[:80]}
        result['url'] = f'https://haveibeenpwned.com/account/{urllib.parse.quote(email)}'
    return result

async def check_email_format_hunter(client, name, company):
    """Hunter.io email format — free autocomplete endpoint reveals company email pattern."""
    result = {'service': 'Email Format Guesser', 'found': True, 'data': {}}
    if not name or not company:
        return result

    parts = name.strip().split()
    if len(parts) < 2:
        parts = [parts[0], parts[0]]

    first, last = parts[0].lower(), parts[-1].lower()
    f, l = first[0], last[0]

    api_key = os.environ.get('HUNTER_API_KEY', '')
    guessed_domain = company.lower().replace(' ', '').replace(',', '').replace('.com','') + '.com'

    # Try Hunter.io domain search to get the real email format
    if api_key:
        try:
            r = await client.get(
                f'https://api.hunter.io/v2/domain-search?domain={guessed_domain}&api_key={api_key}',
                headers=get_api_headers(), timeout=8
            )
            if r.status_code == 200:
                d = r.json().get('data', {})
                pattern = d.get('pattern', '')
                if pattern:
                    guessed_domain = d.get('domain', guessed_domain)
                    result['data']['hunter_pattern'] = pattern
                    result['data']['hunter_emails_found'] = d.get('emails', [])[:5]
        except Exception:
            pass

    guesses = [fmt.format(first=first, last=last, f=f, l=l, domain=guessed_domain)
               for fmt in EMAIL_FORMATS]

    result['data'].update({
        'name': name,
        'company': company,
        'guessed_domain': guessed_domain,
        'email_guesses': guesses,
        'verify_at': 'https://email-checker.net or https://hunter.io/email-verifier',
    })
    return result

async def check_email_reputation(client, email):
    """Check email against free reputation/disposable email APIs."""
    result = {'service': 'Email Reputation', 'found': False, 'data': {}}
    domain = email.split('@')[-1] if '@' in email else ''
    if not domain:
        return result
    try:
        # Check MX records via public DNS-over-HTTPS (Cloudflare)
        r = await client.get(
            f'https://cloudflare-dns.com/dns-query?name={domain}&type=MX',
            headers={**get_api_headers(), 'Accept': 'application/dns-json'}, timeout=8
        )
        if r.status_code == 200:
            d = r.json()
            mx_records = [a.get('data','') for a in d.get('Answer', []) if a.get('type') == 15]
            spf_r = await client.get(
                f'https://cloudflare-dns.com/dns-query?name={domain}&type=TXT',
                headers={**get_api_headers(), 'Accept': 'application/dns-json'}, timeout=8
            )
            spf = ''
            if spf_r.status_code == 200:
                txts = [a.get('data','') for a in spf_r.json().get('Answer', [])]
                spf = next((t for t in txts if 'spf' in t.lower()), '')

            result['found'] = bool(mx_records)
            result['data'] = {
                'domain': domain,
                'mx_records': ', '.join(mx_records[:3]),
                'spf_record': spf[:200],
                'email_provider': _guess_provider(mx_records),
                'domain_valid': bool(mx_records),
            }
    except Exception:
        pass
    return result

def _guess_provider(mx_records):
    mx_str = ' '.join(mx_records).lower()
    if 'google' in mx_str or 'gmail' in mx_str:
        return 'Google Workspace / Gmail'
    if 'outlook' in mx_str or 'microsoft' in mx_str or 'hotmail' in mx_str:
        return 'Microsoft 365 / Outlook'
    if 'yahoo' in mx_str:
        return 'Yahoo Mail'
    if 'proton' in mx_str:
        return 'ProtonMail'
    if 'zoho' in mx_str:
        return 'Zoho Mail'
    if 'mimecast' in mx_str:
        return 'Mimecast (corporate)'
    if 'barracuda' in mx_str:
        return 'Barracuda (corporate)'
    if mx_records:
        return 'Custom / Unknown'
    return 'No MX record found'

async def check_email(email, name, company):
    results = {'checks': []}
    async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
        tasks = []
        if email:
            tasks += [
                check_gravatar(client, email),
                check_hibp(client, email),
                check_email_reputation(client, email),
            ]
        if name and company:
            tasks.append(check_email_format_hunter(client, name, company))

        responses = await asyncio.gather(*tasks)
        results['checks'] = list(responses)

        if email:
            username = email.split('@')[0]
            results['checks'].append({
                'service': 'Username Cross-Reference',
                'found': True,
                'data': {
                    'extracted_username': username,
                    'note': f'Run username scan for "{username}" to find all linked accounts.',
                }
            })
    return results
