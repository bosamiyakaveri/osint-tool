import httpx
import asyncio
import urllib.parse
import os
from modules.headers import get_api_headers, get_headers

async def check_clearbit(client, company):
    result = {'service': 'Company Domain Lookup (Clearbit)', 'found': False, 'data': {}}
    try:
        r = await client.get(
            f'https://autocomplete.clearbit.com/v1/companies/suggest?query={urllib.parse.quote(company)}',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            companies = r.json()
            if companies:
                top = companies[0]
                result['found'] = True
                slug = top.get('name','').lower().replace(' ','-')
                result['data'] = {
                    'name':       top.get('name', ''),
                    'domain':     top.get('domain', ''),
                    'logo':       top.get('logo', ''),
                    'website':    f'https://{top.get("domain","")}',
                    'linkedin':   f'https://www.linkedin.com/company/{slug}',
                    'crunchbase': f'https://www.crunchbase.com/organization/{slug}',
                    'twitter':    f'https://twitter.com/{slug}',
                    'other_matches': [f'{c["name"]} ({c["domain"]})' for c in companies[1:4]],
                }
    except Exception:
        pass
    return result

async def check_dns_intel(client, domain):
    """DNS-over-HTTPS via Cloudflare — 100% legal public infrastructure."""
    result = {'service': 'DNS Intelligence (Cloudflare DoH)', 'found': False, 'data': {}}
    if not domain:
        return result
    try:
        headers = {**get_api_headers(), 'Accept': 'application/dns-json'}

        async def dns_query(name, qtype):
            r = await client.get(
                f'https://cloudflare-dns.com/dns-query?name={name}&type={qtype}',
                headers=headers, timeout=8)
            if r.status_code == 200:
                return [a.get('data','') for a in r.json().get('Answer', [])]
            return []

        mx  = await dns_query(domain, 'MX')
        txt = await dns_query(domain, 'TXT')
        ns  = await dns_query(domain, 'NS')
        a   = await dns_query(domain, 'A')

        spf   = next((t for t in txt if 'v=spf' in t.lower()), '')
        dmarc_r = await dns_query(f'_dmarc.{domain}', 'TXT')
        dmarc = dmarc_r[0] if dmarc_r else ''

        result['found'] = bool(a or mx)
        result['data'] = {
            'domain':       domain,
            'ip_addresses': ', '.join(a[:4]),
            'mx_records':   ', '.join(mx[:3]),
            'nameservers':  ', '.join(ns[:3]),
            'spf_record':   spf[:200],
            'dmarc_record': dmarc[:200],
            'email_provider': _guess_provider(mx),
            'hosting_hint': _guess_hosting(ns),
        }
    except Exception as e:
        result['data'] = {'error': str(e)[:100]}
    return result

async def check_crt_sh(client, domain):
    """Certificate Transparency logs — reveals subdomains legally."""
    result = {'service': 'Certificate Transparency (crt.sh)', 'found': False, 'data': {}}
    if not domain:
        return result
    try:
        r = await client.get(
            f'https://crt.sh/?q=%.{domain}&output=json',
            headers=get_api_headers(), timeout=12)
        if r.status_code == 200:
            certs = r.json()
            subdomains = sorted(set(
                c.get('name_value','').replace('*.','').strip()
                for c in certs
                if domain in c.get('name_value','')
            ))[:30]
            issuers = list(set(c.get('issuer_ca_id','') for c in certs[:10]))
            result['found'] = bool(subdomains)
            result['data'] = {
                'total_certs_found': len(certs),
                'subdomains': subdomains[:25],
                'note': 'Subdomains discovered via public SSL/TLS certificate logs.',
            }
    except Exception as e:
        result['data'] = {'error': str(e)[:100]}
    return result

async def check_wayback(client, domain):
    """Archive.org Wayback Machine — fully public API."""
    result = {'service': 'Wayback Machine (Archive.org)', 'found': False, 'data': {}}
    if not domain:
        return result
    try:
        r = await client.get(
            f'https://archive.org/wayback/available?url={domain}',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            snap = d.get('archived_snapshots', {}).get('closest', {})
            if snap.get('available'):
                result['found'] = True
                result['data'] = {
                    'closest_snapshot': snap.get('url',''),
                    'timestamp':        snap.get('timestamp',''),
                    'status':           snap.get('status',''),
                    'all_snapshots':    f'https://web.archive.org/web/*/{domain}',
                }
    except Exception:
        pass
    return result

async def check_wikipedia(client, name):
    """Wikipedia/Wikidata API — public figures."""
    result = {'service': 'Wikipedia / Public Record', 'found': False, 'data': {}}
    if not name:
        return result
    try:
        r = await client.get(
            f'https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(name)}&format=json&srlimit=3',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            results_list = r.json().get('query', {}).get('search', [])
            if results_list:
                result['found'] = True
                result['data'] = {
                    'matches': [
                        {'title': x['title'],
                         'snippet': x.get('snippet','').replace('<span class="searchmatch">','').replace('</span>','')[:150],
                         'url': f'https://en.wikipedia.org/wiki/{urllib.parse.quote(x["title"].replace(" ","_"))}'}
                        for x in results_list
                    ]
                }
    except Exception:
        pass
    return result

async def check_wikidata(client, name):
    """Wikidata structured data API."""
    result = {'service': 'Wikidata Entity Search', 'found': False, 'data': {}}
    if not name:
        return result
    try:
        r = await client.get(
            f'https://www.wikidata.org/w/api.php?action=wbsearchentities&search={urllib.parse.quote(name)}&language=en&format=json&limit=3',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            items = r.json().get('search', [])
            if items:
                result['found'] = True
                result['data'] = {
                    'matches': [
                        {'label': x.get('label',''), 'description': x.get('description',''),
                         'id': x.get('id',''),
                         'url': f'https://www.wikidata.org/wiki/{x.get("id","")}'}
                        for x in items
                    ]
                }
    except Exception:
        pass
    return result

def _guess_provider(mx):
    s = ' '.join(mx).lower()
    if 'google' in s or 'gmail' in s:   return 'Google Workspace'
    if 'microsoft' in s or 'outlook' in s: return 'Microsoft 365'
    if 'yahoo' in s:                     return 'Yahoo Mail'
    if 'proton' in s:                    return 'ProtonMail'
    if 'zoho' in s:                      return 'Zoho Mail'
    if mx:                               return 'Custom mail server'
    return 'Unknown'

def _guess_hosting(ns):
    s = ' '.join(ns).lower()
    if 'cloudflare' in s: return 'Cloudflare'
    if 'awsdns' in s:     return 'AWS Route 53'
    if 'azure' in s:      return 'Azure DNS'
    if 'google' in s:     return 'Google Cloud DNS'
    if 'namecheap' in s:  return 'Namecheap'
    if 'godaddy' in s:    return 'GoDaddy'
    if ns:                return ns[0]
    return 'Unknown'

async def check_company(company, college, name):
    results = {'checks': []}

    # Derive domain from company name
    domain = ''
    if company:
        domain = company.lower().replace(' ','').replace(',','').replace('.com','') + '.com'

    async with httpx.AsyncClient(follow_redirects=True, timeout=12) as client:
        tasks = []
        if company:
            tasks += [
                check_clearbit(client, company),
                check_dns_intel(client, domain),
                check_crt_sh(client, domain),
                check_wayback(client, domain),
            ]
        if name:
            tasks += [
                check_wikipedia(client, name),
                check_wikidata(client, name),
            ]
        if college:
            college_domain = college.lower().replace(' ','').replace('university','').replace('college','').strip() + '.edu'
            tasks += [
                check_dns_intel(client, college_domain),
                check_crt_sh(client, college_domain),
            ]

        responses = await asyncio.gather(*tasks)
        results['checks'] = list(responses)

    # Always add manual search links
    if company:
        results['checks'].append({
            'service': 'Manual Research Links',
            'found': True,
            'data': {
                'linkedin_company':  f'https://www.linkedin.com/search/results/companies/?keywords={urllib.parse.quote(company)}',
                'crunchbase':        f'https://www.crunchbase.com/textsearch?q={urllib.parse.quote(company)}',
                'glassdoor':         f'https://www.glassdoor.com/Search/results.htm?keyword={urllib.parse.quote(company)}',
                'opencorporates':    f'https://opencorporates.com/companies?q={urllib.parse.quote(company)}',
                'google_news':       f'https://news.google.com/search?q={urllib.parse.quote(company)}',
            }
        })

    return results
