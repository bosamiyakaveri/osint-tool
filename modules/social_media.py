import httpx
import asyncio
import urllib.parse
from modules.headers import get_headers, get_api_headers

async def check_github(client, username):
    result = {'platform': 'GitHub', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://api.github.com/users/{username}',
                             headers=get_api_headers(), timeout=10)
        if r.status_code == 200:
            d = r.json()
            result['found'] = True
            result['url'] = f'https://github.com/{username}'

            # Also fetch orgs
            orgs_r = await client.get(f'https://api.github.com/users/{username}/orgs',
                                      headers=get_api_headers(), timeout=8)
            orgs = [o.get('login','') for o in orgs_r.json()] if orgs_r.status_code == 200 else []

            result['data'] = {
                'name': d.get('name', ''),
                'bio': d.get('bio', ''),
                'company': d.get('company', ''),
                'location': d.get('location', ''),
                'email': d.get('email', ''),
                'blog': d.get('blog', ''),
                'twitter_username': d.get('twitter_username', ''),
                'public_repos': d.get('public_repos', 0),
                'public_gists': d.get('public_gists', 0),
                'followers': d.get('followers', 0),
                'following': d.get('following', 0),
                'avatar': d.get('avatar_url', ''),
                'created_at': d.get('created_at', ''),
                'updated_at': d.get('updated_at', ''),
                'hireable': d.get('hireable', False),
                'organizations': ', '.join(orgs) if orgs else '',
            }
    except Exception:
        pass
    return result

async def check_reddit(client, username):
    result = {'platform': 'Reddit', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://www.reddit.com/user/{username}/about.json',
                             headers={**get_api_headers(), 'Accept': 'application/json'}, timeout=10)
        if r.status_code == 200:
            d = r.json().get('data', {})
            if d.get('name'):
                result['found'] = True
                result['url'] = f'https://www.reddit.com/u/{username}'
                result['data'] = {
                    'name': d.get('name', ''),
                    'link_karma': d.get('link_karma', 0),
                    'comment_karma': d.get('comment_karma', 0),
                    'total_karma': d.get('total_karma', 0),
                    'is_gold': d.get('is_gold', False),
                    'is_mod': d.get('is_mod', False),
                    'created_utc': d.get('created_utc', ''),
                    'icon_img': d.get('icon_img', ''),
                }
    except Exception:
        pass
    return result

async def check_hackernews(client, username):
    result = {'platform': 'Hacker News', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://hacker-news.firebaseio.com/v0/user/{username}.json',
                             headers=get_api_headers(), timeout=8)
        if r.status_code == 200 and r.json():
            d = r.json()
            result['found'] = True
            result['url'] = f'https://news.ycombinator.com/user?id={username}'
            result['data'] = {
                'karma': d.get('karma', 0),
                'about': d.get('about', '').replace('<p>', ' ').replace('</p>', '')[:200],
                'created': d.get('created', ''),
                'submitted_count': len(d.get('submitted', [])),
            }
    except Exception:
        pass
    return result

async def check_keybase(client, username):
    result = {'platform': 'Keybase', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://keybase.io/_/api/1.0/user/lookup.json?username={username}',
                             headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            if d.get('status', {}).get('code') == 0:
                them = d.get('them', {})
                if them:
                    result['found'] = True
                    result['url'] = f'https://keybase.io/{username}'
                    proofs = them.get('proofs_summary', {}).get('all', [])
                    proof_list = [f"{p.get('proof_type')}: {p.get('nametag')}" for p in proofs]
                    profile = them.get('profile', {})
                    result['data'] = {
                        'full_name': profile.get('full_name', ''),
                        'location': profile.get('location', ''),
                        'bio': profile.get('bio', ''),
                        'identity_proofs': ', '.join(proof_list) if proof_list else 'none',
                        'avatar': them.get('pictures', {}).get('primary', {}).get('url', ''),
                    }
    except Exception:
        pass
    return result

async def check_github_search(client, name):
    """Search GitHub by full name — finds people even if username is unknown."""
    result = {'platform': 'GitHub (Name Search)', 'found': False, 'data': {}}
    try:
        q = urllib.parse.quote(f'"{name}" in:name')
        r = await client.get(f'https://api.github.com/search/users?q={q}&per_page=5',
                             headers=get_api_headers(), timeout=10)
        if r.status_code == 200:
            items = r.json().get('items', [])
            if items:
                result['found'] = True
                result['data'] = {
                    'matches': [{'login': u['login'], 'url': u['html_url'], 'avatar': u['avatar_url']}
                                for u in items[:5]],
                    'total_count': r.json().get('total_count', 0),
                }
    except Exception:
        pass
    return result

async def check_npm(client, username):
    result = {'platform': 'NPM (Developer)', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://www.npmjs.com/~{username}',
                             headers=get_headers(), timeout=8)
        if r.status_code == 200 and username.lower() in r.text.lower():
            result['found'] = True
            result['url'] = f'https://www.npmjs.com/~{username}'
            result['data'] = {'note': 'NPM developer profile found. Click to see published packages.'}
    except Exception:
        pass
    return result

async def check_pypi(client, username):
    result = {'platform': 'PyPI (Python Packages)', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://pypi.org/user/{username}/',
                             headers=get_headers(), timeout=8)
        if r.status_code == 200 and 'pypi' in r.text.lower():
            result['found'] = True
            result['url'] = f'https://pypi.org/user/{username}/'
            result['data'] = {'note': 'PyPI profile found. Click to view published Python packages.'}
    except Exception:
        pass
    return result

async def check_social_media(username, name):
    results = []
    async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
        tasks = []
        if username:
            tasks += [
                check_github(client, username),
                check_reddit(client, username),
                check_hackernews(client, username),
                check_keybase(client, username),
                check_npm(client, username),
                check_pypi(client, username),
            ]
        if name:
            tasks.append(check_github_search(client, name))

        responses = await asyncio.gather(*tasks)
        results = list(responses)

    # Always add manual-check links for platforms that block bots
    manual = [
        {'platform': 'Twitter / X',  'found': True, 'manual': True,
         'url': f'https://twitter.com/{username}' if username else f'https://twitter.com/search?q={urllib.parse.quote(name or "")}',
         'data': {'note': 'Twitter blocks automated checks. Link generated — verify manually.'}},
        {'platform': 'Instagram',    'found': True, 'manual': True,
         'url': f'https://www.instagram.com/{username}/' if username else f'https://www.instagram.com/explore/search/?q={urllib.parse.quote(name or "")}',
         'data': {'note': 'Instagram requires login for profile checks.'}},
        {'platform': 'LinkedIn',     'found': True, 'manual': True,
         'url': f'https://www.linkedin.com/in/{username}' if username else f'https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(name or "")}',
         'data': {'note': 'LinkedIn blocks bots. Links generated for manual review.'}},
        {'platform': 'TikTok',       'found': True, 'manual': True,
         'url': f'https://www.tiktok.com/@{username}' if username else f'https://www.tiktok.com/search?q={urllib.parse.quote(name or "")}',
         'data': {'note': 'TikTok blocks automated checks. Verify manually.'}},
        {'platform': 'YouTube',      'found': True, 'manual': True,
         'url': f'https://www.youtube.com/@{username}' if username else f'https://www.youtube.com/results?search_query={urllib.parse.quote(name or "")}',
         'data': {'note': 'YouTube search link generated.'}},
    ]
    results.extend(manual)
    return {'platforms': results}
