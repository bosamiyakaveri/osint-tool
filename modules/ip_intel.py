"""
IP Intelligence Module
Free APIs — no key required:
  - ip-api.com       → IP geolocation (city, ISP, timezone, lat/lon)
  - ipapi.co         → IP enrichment (ASN, currency, calling code)
  - Cloudflare DoH   → reverse DNS hostname lookup
"""
import httpx
import asyncio
import re
from modules.headers import get_api_headers

async def check_ip_geolocation(client, ip_or_domain):
    result = {'service': 'IP Geolocation (ip-api.com)', 'found': False, 'data': {}}
    try:
        fields = 'status,message,country,countryCode,region,regionName,city,zip,lat,lon,timezone,isp,org,as,query'
        r = await client.get(
            f'http://ip-api.com/json/{ip_or_domain}?fields={fields}',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            if d.get('status') == 'success':
                result['found'] = True
                result['data'] = {
                    'ip':           d.get('query', ''),
                    'city':         d.get('city', ''),
                    'region':       d.get('regionName', ''),
                    'country':      d.get('country', ''),
                    'country_code': d.get('countryCode', ''),
                    'zip':          d.get('zip', ''),
                    'coordinates':  f'{d.get("lat","")}, {d.get("lon","")}',
                    'timezone':     d.get('timezone', ''),
                    'isp':          d.get('isp', ''),
                    'organization': d.get('org', ''),
                    'asn':          d.get('as', ''),
                    'map_link':     f'https://www.google.com/maps?q={d.get("lat","")},{d.get("lon","")}',
                }
    except Exception:
        pass
    return result

async def check_ip_enrichment(client, ip_or_domain):
    result = {'service': 'IP Enrichment (ipapi.co)', 'found': False, 'data': {}}
    try:
        r = await client.get(
            f'https://ipapi.co/{ip_or_domain}/json/',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            if not d.get('error'):
                result['found'] = True
                result['data'] = {
                    'ip':              d.get('ip', ''),
                    'hostname':        d.get('org', ''),
                    'asn':             d.get('asn', ''),
                    'currency':        f'{d.get("currency_name","")} ({d.get("currency","")})',
                    'calling_code':    d.get('country_calling_code', ''),
                    'languages':       d.get('languages', ''),
                    'in_eu':           '✅ Yes' if d.get('in_eu') else '❌ No',
                    'continent':       d.get('continent_code', ''),
                    'utc_offset':      d.get('utc_offset', ''),
                }
    except Exception:
        pass
    return result

async def check_reverse_dns(client, ip_or_domain):
    result = {'service': 'Reverse DNS (Cloudflare DoH)', 'found': False, 'data': {}}
    try:
        headers = {**get_api_headers(), 'Accept': 'application/dns-json'}
        r = await client.get(
            f'https://cloudflare-dns.com/dns-query?name={ip_or_domain}&type=PTR',
            headers=headers, timeout=8)
        if r.status_code == 200:
            answers = r.json().get('Answer', [])
            if answers:
                result['found'] = True
                result['data'] = {
                    'hostnames': ', '.join(a.get('data','') for a in answers),
                    'ttl': answers[0].get('TTL', ''),
                }
    except Exception:
        pass
    return result

def extract_domain_from_email(email):
    if '@' in email:
        return email.split('@')[1]
    return ''

async def check_ip_intel(email, company):
    results = {'checks': []}
    target = ''
    if email:
        target = extract_domain_from_email(email)
    elif company:
        target = company.lower().replace(' ', '') + '.com'

    if not target:
        return results

    async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
        tasks = [
            check_ip_geolocation(client, target),
            check_ip_enrichment(client, target),
            check_reverse_dns(client, target),
        ]
        responses = await asyncio.gather(*tasks)
        results['checks'] = list(responses)

    return results
