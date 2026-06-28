"""
Name Intelligence Module
Free APIs — no key required:
  - genderize.io  → gender prediction from first name
  - agify.io      → age prediction from first name
  - nationalize.io → nationality prediction from first name
  - universities API → find universities by name/country
"""
import httpx
import asyncio
import urllib.parse
from modules.headers import get_api_headers

async def check_genderize(client, first_name):
    result = {'service': 'Gender Prediction (genderize.io)', 'found': False, 'data': {}}
    try:
        r = await client.get(
            f'https://api.genderize.io?name={urllib.parse.quote(first_name)}',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            if d.get('gender'):
                result['found'] = True
                prob = round((d.get('probability', 0) * 100), 1)
                result['data'] = {
                    'first_name':  d.get('name', first_name),
                    'gender':      d.get('gender', '').upper(),
                    'probability': f'{prob}%',
                    'sample_size': f'{d.get("count", 0):,} records',
                    'note': 'Statistical prediction based on 1B+ name records.'
                }
    except Exception:
        pass
    return result

async def check_agify(client, first_name):
    result = {'service': 'Age Prediction (agify.io)', 'found': False, 'data': {}}
    try:
        r = await client.get(
            f'https://api.agify.io?name={urllib.parse.quote(first_name)}',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            if d.get('age'):
                result['found'] = True
                result['data'] = {
                    'first_name':   d.get('name', first_name),
                    'predicted_age': d.get('age', ''),
                    'sample_size':  f'{d.get("count", 0):,} records',
                    'note': 'Statistical age prediction — not exact, use as a signal only.'
                }
    except Exception:
        pass
    return result

async def check_nationalize(client, first_name):
    result = {'service': 'Nationality Prediction (nationalize.io)', 'found': False, 'data': {}}
    try:
        r = await client.get(
            f'https://api.nationalize.io?name={urllib.parse.quote(first_name)}',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            countries = d.get('country', [])
            if countries:
                result['found'] = True
                country_list = [
                    f'{c["country_id"]} ({round(c["probability"]*100, 1)}%)'
                    for c in countries[:5]
                ]
                result['data'] = {
                    'first_name': d.get('name', first_name),
                    'top_nationalities': ', '.join(country_list),
                    'most_likely': countries[0]['country_id'] if countries else '',
                    'confidence': f'{round(countries[0]["probability"]*100, 1)}%' if countries else '',
                    'note': 'Statistical nationality prediction — not definitive.'
                }
    except Exception:
        pass
    return result

async def check_universities(client, college_name):
    result = {'service': 'University Database (hipolabs.com)', 'found': False, 'data': {}}
    try:
        r = await client.get(
            f'http://universities.hipolabs.com/search?name={urllib.parse.quote(college_name)}',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            unis = r.json()
            if unis:
                result['found'] = True
                result['data'] = {
                    'matches_found': len(unis),
                    'universities': [
                        {
                            'name':     u.get('name', ''),
                            'country':  u.get('country', ''),
                            'domains':  ', '.join(u.get('domains', [])),
                            'web_page': u.get('web_pages', [''])[0],
                        }
                        for u in unis[:5]
                    ]
                }
    except Exception:
        pass
    return result

async def check_name_intel(name, college):
    results = {'checks': []}
    if not name and not college:
        return results

    first_name = name.split()[0] if name else ''

    async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
        tasks = []
        if first_name:
            tasks += [
                check_genderize(client, first_name),
                check_agify(client, first_name),
                check_nationalize(client, first_name),
            ]
        if college:
            tasks.append(check_universities(client, college))

        responses = await asyncio.gather(*tasks)
        results['checks'] = list(responses)

    return results
