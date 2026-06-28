import httpx
import asyncio
import urllib.parse
from modules.headers import get_headers, get_api_headers

async def check_badoo(client, username):
    result = {'platform': 'Badoo', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://badoo.com/profile/{username}',
                             headers=get_headers(referer='https://badoo.com/'), timeout=10)
        if r.status_code == 200 and username.lower() in r.text.lower() and 'profile' in r.url.path:
            result['found'] = True
            result['url'] = str(r.url)
            result['data'] = {'note': 'Badoo profile found. Verify manually.'}
    except Exception:
        pass
    return result

async def check_okcupid(client, username):
    result = {'platform': 'OkCupid', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://www.okcupid.com/profile/{username}',
                             headers=get_headers(referer='https://www.okcupid.com/'), timeout=10)
        if r.status_code == 200 and username.lower() in r.text.lower():
            result['found'] = True
            result['url'] = f'https://www.okcupid.com/profile/{username}'
            result['data'] = {'note': 'OkCupid profile found.'}
    except Exception:
        pass
    return result

async def check_pof(client, username):
    result = {'platform': 'Plenty of Fish', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://www.pof.com/viewprofile.aspx?profile_id={username}',
                             headers=get_headers(), timeout=10)
        if r.status_code == 200 and 'profile' in r.text.lower() and 'not found' not in r.text.lower():
            result['found'] = True
            result['url'] = f'https://www.pof.com/viewprofile.aspx?profile_id={username}'
            result['data'] = {'note': 'POF profile may exist. Verify manually.'}
    except Exception:
        pass
    return result

async def check_dating_apps(username, name):
    results = {'platforms': []}
    async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
        tasks = [
            check_badoo(client, username),
            check_okcupid(client, username),
            check_pof(client, username),
        ]
        responses = await asyncio.gather(*tasks)
        results['platforms'] = list(responses)

    # Platforms that require auth get Google dork links instead
    search_targets = [
        ('Tinder',   f'site:tinder.com "{username or name}"'),
        ('Bumble',   f'site:bumble.com "{username or name}"'),
        ('Hinge',    f'site:hinge.co "{username or name}"'),
        ('Zoosk',    f'site:zoosk.com "{username or name}"'),
    ]
    for platform, query in search_targets:
        results['platforms'].append({
            'platform': platform,
            'found': True,
            'manual': True,
            'url': f'https://www.google.com/search?q={urllib.parse.quote(query)}',
            'data': {'note': f'{platform} blocks automated checks. Google dork link provided — click to search.'}
        })

    return results
