import httpx
import asyncio
import json
import os
from modules.headers import get_headers

SITES_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'sites.json')
with open(SITES_FILE) as f:
    SITES = json.load(f)

# Known "not found" page indicators — prevents false positives
NOT_FOUND_INDICATORS = [
    'page not found', '404', 'user not found', 'this account doesn\'t exist',
    'no user found', 'profile not found', 'does not exist', 'couldn\'t find',
    'sorry, this page', 'account suspended', 'this page isn\'t available',
]

async def check_single(client, site, username):
    url = site['url'].replace('{}', username)
    for attempt in range(2):  # retry once on failure
        try:
            r = await client.get(url, timeout=10, follow_redirects=True,
                                 headers=get_headers())
            check = site.get('check', 'status')
            exists_if = site.get('exists_if', 200)

            if check == 'status':
                found = r.status_code == exists_if
            elif check == 'html':
                needle = str(exists_if).replace('{}', username)
                body_lower = r.text.lower()
                # Positive match AND no not-found indicators
                found = (needle.lower() in r.text) and not any(
                    n in body_lower for n in NOT_FOUND_INDICATORS
                )
            else:
                found = False

            # Extra false-positive guard: final URL shouldn't redirect to homepage
            final_url = str(r.url)
            if found and username.lower() not in final_url.lower():
                # If the username isn't in the final URL it likely redirected to homepage
                if site.get('check') == 'status':
                    found = False

            return {'site': site['name'], 'url': url, 'found': found, 'status': r.status_code}

        except (httpx.TimeoutException, httpx.ConnectError):
            if attempt == 0:
                await asyncio.sleep(1)
                continue
            return {'site': site['name'], 'url': url, 'found': False, 'status': 0}
        except Exception:
            return {'site': site['name'], 'url': url, 'found': False, 'status': 0}

async def check_username(username):
    results = {'found': [], 'not_found': [], 'total': len(SITES)}
    limits = httpx.Limits(max_connections=30, max_keepalive_connections=15)
    async with httpx.AsyncClient(limits=limits) as client:
        # Batch in groups of 50 to avoid overwhelming servers
        batch_size = 50
        for i in range(0, len(SITES), batch_size):
            batch = SITES[i:i+batch_size]
            tasks = [check_single(client, site, username) for site in batch]
            responses = await asyncio.gather(*tasks)
            for r in responses:
                if r['found']:
                    results['found'].append({'site': r['site'], 'url': r['url']})
                else:
                    results['not_found'].append({'site': r['site'], 'url': r['url']})
            await asyncio.sleep(0.2)  # small pause between batches
    return results
