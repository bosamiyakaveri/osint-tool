import httpx
import asyncio
from modules.headers import get_api_headers, get_headers

async def check_steam(client, username):
    result = {'platform': 'Steam', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://steamcommunity.com/id/{username}/?xml=1',
                             headers=get_headers(), timeout=10)
        if r.status_code == 200 and '<steamID64>' in r.text:
            import re
            result['found'] = True
            result['url'] = f'https://steamcommunity.com/id/{username}'
            steam_id  = re.search(r'<steamID64>(\d+)</steamID64>', r.text)
            real_name = re.search(r'<realname><!\[CDATA\[(.+?)\]\]></realname>', r.text)
            summary   = re.search(r'<summary><!\[CDATA\[(.+?)\]\]></summary>', r.text)
            location  = re.search(r'<location><!\[CDATA\[(.+?)\]\]></location>', r.text)
            member_since = re.search(r'<memberSince><!\[CDATA\[(.+?)\]\]></memberSince>', r.text)
            result['data'] = {
                'steam_id64':   steam_id.group(1) if steam_id else '',
                'real_name':    real_name.group(1) if real_name else '',
                'location':     location.group(1) if location else '',
                'member_since': member_since.group(1) if member_since else '',
                'summary':      (summary.group(1) if summary else '')[:200],
                'games_url':    f'https://steamcommunity.com/id/{username}/games?tab=all',
                'friends_url':  f'https://steamcommunity.com/id/{username}/friends',
            }
    except Exception:
        pass
    return result

async def check_roblox(client, username):
    result = {'platform': 'Roblox', 'found': False, 'data': {}}
    try:
        r = await client.get(
            f'https://api.roblox.com/users/get-by-username?username={username}',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            if d.get('Id'):
                uid = d['Id']
                result['found'] = True
                result['url'] = f'https://www.roblox.com/users/{uid}/profile'
                # Fetch extra info
                info_r = await client.get(f'https://users.roblox.com/v1/users/{uid}',
                                          headers=get_api_headers(), timeout=8)
                info = info_r.json() if info_r.status_code == 200 else {}
                result['data'] = {
                    'user_id':     uid,
                    'username':    d.get('Username', ''),
                    'display_name':info.get('displayName', ''),
                    'description': info.get('description', '')[:200],
                    'created':     info.get('created', ''),
                    'is_banned':   info.get('isBanned', False),
                }
    except Exception:
        pass
    return result

async def check_minecraft(client, username):
    result = {'platform': 'Minecraft', 'found': False, 'data': {}}
    try:
        r = await client.get(
            f'https://api.mojang.com/users/profiles/minecraft/{username}',
            headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            result['found'] = True
            result['url'] = f'https://namemc.com/profile/{d.get("id", username)}'
            result['data'] = {
                'username':    d.get('name', ''),
                'uuid':        d.get('id', ''),
                'namemc_url':  f'https://namemc.com/profile/{d.get("id", username)}',
                'skin_url':    f'https://crafatar.com/renders/body/{d.get("id","")}?overlay',
                'head_url':    f'https://crafatar.com/avatars/{d.get("id","")}?overlay',
            }
    except Exception:
        pass
    return result

async def check_psn(client, username):
    result = {'platform': 'PlayStation Network', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://psnprofiles.com/{username}',
                             headers=get_headers(referer='https://psnprofiles.com/'), timeout=10)
        if r.status_code == 200 and 'trophies' in r.text.lower() and username.lower() in r.text.lower():
            import re
            result['found'] = True
            result['url'] = f'https://psnprofiles.com/{username}'
            level = re.search(r'Level\s*<[^>]+>\s*(\d+)', r.text)
            trophies = re.search(r'(\d+)\s*trophies', r.text, re.I)
            result['data'] = {
                'profile_url': f'https://psnprofiles.com/{username}',
                'level':    level.group(1) if level else '',
                'trophies': trophies.group(1) if trophies else '',
                'note': 'PSN profile found via PSNProfiles.',
            }
    except Exception:
        pass
    return result

async def check_xbox(client, username):
    result = {'platform': 'Xbox', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://xboxgamertag.com/search/{username}',
                             headers=get_headers(), timeout=10)
        if r.status_code == 200 and 'Gamertag' in r.text and username.lower() in r.text.lower():
            import re
            result['found'] = True
            result['url'] = f'https://xboxgamertag.com/search/{username}'
            gs = re.search(r'Gamerscore[^\d]*(\d[\d,]+)', r.text)
            result['data'] = {
                'gamertag':   username,
                'gamerscore': gs.group(1) if gs else '',
                'lookup_url': f'https://xboxgamertag.com/search/{username}',
            }
    except Exception:
        pass
    return result

async def check_chess(client, username):
    result = {'platform': 'Chess.com', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://api.chess.com/pub/player/{username}',
                             headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            # Fetch stats too
            stats_r = await client.get(f'https://api.chess.com/pub/player/{username}/stats',
                                       headers=get_api_headers(), timeout=8)
            stats = stats_r.json() if stats_r.status_code == 200 else {}
            blitz  = stats.get('chess_blitz',  {}).get('last', {}).get('rating', '')
            bullet = stats.get('chess_bullet', {}).get('last', {}).get('rating', '')
            rapid  = stats.get('chess_rapid',  {}).get('last', {}).get('rating', '')
            result['found'] = True
            result['url'] = d.get('url', f'https://www.chess.com/member/{username}')
            result['data'] = {
                'username':     d.get('username', ''),
                'name':         d.get('name', ''),
                'title':        d.get('title', ''),
                'followers':    d.get('followers', 0),
                'country':      d.get('country', '').split('/')[-1],
                'location':     d.get('location', ''),
                'joined':       d.get('joined', ''),
                'last_online':  d.get('last_online', ''),
                'status':       d.get('status', ''),
                'rating_blitz': blitz,
                'rating_bullet':bullet,
                'rating_rapid': rapid,
                'avatar':       d.get('avatar', ''),
            }
    except Exception:
        pass
    return result

async def check_lichess(client, username):
    result = {'platform': 'Lichess', 'found': False, 'data': {}}
    try:
        r = await client.get(f'https://lichess.org/api/user/{username}',
                             headers=get_api_headers(), timeout=8)
        if r.status_code == 200:
            d = r.json()
            perfs = d.get('perfs', {})
            result['found'] = True
            result['url'] = f'https://lichess.org/@/{username}'
            result['data'] = {
                'username':       d.get('username', ''),
                'title':          d.get('title', ''),
                'bio':            d.get('profile', {}).get('bio', '')[:200],
                'real_name':      d.get('profile', {}).get('realName', ''),
                'location':       d.get('profile', {}).get('location', ''),
                'country':        d.get('profile', {}).get('country', ''),
                'created_at':     d.get('createdAt', ''),
                'last_seen':      d.get('seenAt', ''),
                'games_played':   d.get('count', {}).get('all', 0),
                'rating_blitz':   perfs.get('blitz', {}).get('rating', ''),
                'rating_bullet':  perfs.get('bullet', {}).get('rating', ''),
                'rating_rapid':   perfs.get('rapid', {}).get('rating', ''),
                'is_patron':      d.get('patron', False),
            }
    except Exception:
        pass
    return result

async def check_gaming(username):
    results = {'platforms': []}
    async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
        tasks = [
            check_steam(client, username),
            check_roblox(client, username),
            check_minecraft(client, username),
            check_psn(client, username),
            check_xbox(client, username),
            check_chess(client, username),
            check_lichess(client, username),
        ]
        responses = await asyncio.gather(*tasks)
        results['platforms'] = list(responses)
    return results
