import urllib.parse
import os

def build_query(q):
    return 'https://www.google.com/search?q=' + urllib.parse.quote(q)

def build_cse_query(q):
    """Google Custom Search API — 100 free queries/day, returns JSON."""
    api_key = os.environ.get('GOOGLE_CSE_KEY', '')
    cx      = os.environ.get('GOOGLE_CSE_CX', '')
    if api_key and cx:
        return f'https://www.googleapis.com/customsearch/v1?key={api_key}&cx={cx}&q={urllib.parse.quote(q)}'
    return None

def generate_dorks(name, username, email, company, college):
    dorks = []

    # ── FULL NAME DORKS ─────────────────────────────────────────────
    if name:
        dorks += [
            {'category': 'Identity',   'label': f'"{name}" — Web-wide name search',
             'query': f'"{name}"', 'url': build_query(f'"{name}"')},
            {'category': 'Identity',   'label': f'"{name}" — Social profiles only',
             'query': f'"{name}" site:linkedin.com OR site:twitter.com OR site:facebook.com OR site:instagram.com',
             'url': build_query(f'"{name}" site:linkedin.com OR site:twitter.com OR site:facebook.com OR site:instagram.com')},
            {'category': 'Documents',  'label': f'"{name}" — CVs and PDFs',
             'query': f'"{name}" filetype:pdf OR filetype:doc OR filetype:docx',
             'url': build_query(f'"{name}" filetype:pdf OR filetype:doc OR filetype:docx')},
            {'category': 'Documents',  'label': f'"{name}" — Portfolio / Resume pages',
             'query': f'"{name}" resume OR cv OR portfolio OR "curriculum vitae"',
             'url': build_query(f'"{name}" resume OR cv OR portfolio OR "curriculum vitae"')},
            {'category': 'Contact',    'label': f'"{name}" — Email address mentions',
             'query': f'"{name}" email OR "@" OR "contact"',
             'url': build_query(f'"{name}" email OR "@" OR contact')},
            {'category': 'Contact',    'label': f'"{name}" — Phone number mentions',
             'query': f'"{name}" phone OR mobile OR "contact number"',
             'url': build_query(f'"{name}" phone OR mobile OR "contact number"')},
            {'category': 'Media',      'label': f'"{name}" — News & press mentions',
             'query': f'"{name}" site:news.google.com OR site:reuters.com OR site:bbc.com OR inurl:news',
             'url': build_query(f'"{name}" site:news.google.com OR site:reuters.com OR site:bbc.com')},
            {'category': 'Developer',  'label': f'"{name}" — GitHub & dev profiles',
             'query': f'"{name}" site:github.com OR site:stackoverflow.com OR site:dev.to',
             'url': build_query(f'"{name}" site:github.com OR site:stackoverflow.com OR site:dev.to')},
            {'category': 'Media',      'label': f'"{name}" — Images (Google Images)',
             'query': f'"{name}"',
             'url': f'https://www.google.com/search?q={urllib.parse.quote(name)}&tbm=isch'},
            {'category': 'Archives',   'label': f'"{name}" — Wayback Machine archives',
             'query': f'site:web.archive.org "{name}"',
             'url': build_query(f'site:web.archive.org "{name}"')},
            {'category': 'Leaks',      'label': f'"{name}" — Pastebin / data leaks',
             'query': f'"{name}" site:pastebin.com OR site:ghostbin.com OR site:hastebin.com',
             'url': build_query(f'"{name}" site:pastebin.com OR site:ghostbin.com')},
            {'category': 'Identity',   'label': f'"{name}" — Minus LinkedIn & Facebook (other results)',
             'query': f'"{name}" -site:linkedin.com -site:facebook.com -site:twitter.com',
             'url': build_query(f'"{name}" -site:linkedin.com -site:facebook.com -site:twitter.com')},
        ]

    # ── USERNAME DORKS ──────────────────────────────────────────────
    if username:
        dorks += [
            {'category': 'Username',   'label': f'"{username}" — Username web search',
             'query': f'"{username}"', 'url': build_query(f'"{username}"')},
            {'category': 'Username',   'label': f'inurl:{username} — URLs containing username',
             'query': f'inurl:{username}',
             'url': build_query(f'inurl:{username}')},
            {'category': 'Username',   'label': f'"{username}" — Profile pages',
             'query': f'"{username}" profile OR "about me" OR bio',
             'url': build_query(f'"{username}" profile OR "about me" OR bio')},
            {'category': 'Developer',  'label': f'"{username}" — GitHub repos & gists',
             'query': f'site:github.com "{username}"',
             'url': build_query(f'site:github.com "{username}"')},
            {'category': 'Username',   'label': f'"{username}" — Reddit posts/comments',
             'query': f'site:reddit.com "{username}"',
             'url': build_query(f'site:reddit.com "{username}"')},
            {'category': 'Leaks',      'label': f'"{username}" — Pastebin mentions',
             'query': f'site:pastebin.com "{username}"',
             'url': build_query(f'site:pastebin.com "{username}"')},
        ]

    # ── EMAIL DORKS ─────────────────────────────────────────────────
    if email:
        dorks += [
            {'category': 'Email',      'label': f'"{email}" — Direct email search',
             'query': f'"{email}"', 'url': build_query(f'"{email}"')},
            {'category': 'Leaks',      'label': f'"{email}" — Pastebin data leaks',
             'query': f'"{email}" site:pastebin.com',
             'url': build_query(f'"{email}" site:pastebin.com')},
            {'category': 'Leaks',      'label': f'"{email}" — Breach/leaked databases',
             'query': f'"{email}" leaked OR breach OR dump OR database',
             'url': build_query(f'"{email}" leaked OR breach OR dump OR database')},
            {'category': 'Email',      'label': f'"{email}" — Forum registrations',
             'query': f'"{email}" forum OR registered OR signup OR account',
             'url': build_query(f'"{email}" forum OR registered OR signup OR account')},
        ]

    # ── COMPANY DORKS ───────────────────────────────────────────────
    if company:
        target = f'"{name}"' if name else f'"{username}"' if username else ''
        dorks += [
            {'category': 'Company',    'label': f'{target} at "{company}" — LinkedIn',
             'query': f'{target} "{company}" site:linkedin.com',
             'url': build_query(f'{target} "{company}" site:linkedin.com')},
            {'category': 'Company',    'label': f'"{company}" employees directory',
             'query': f'"{company}" employees OR team OR staff OR directory site:linkedin.com',
             'url': build_query(f'"{company}" employees OR team site:linkedin.com')},
            {'category': 'Company',    'label': f'"{company}" — Email format discovery',
             'query': f'"{company}" email format OR "@{company.lower().replace(" ","")}.com"',
             'url': build_query(f'"{company}" email format')},
            {'category': 'Company',    'label': f'"{company}" — News & press',
             'query': f'"{company}" news OR "press release" OR funding OR acquired',
             'url': build_query(f'"{company}" news OR "press release" OR funding')},
            {'category': 'Company',    'label': f'"{company}" — OpenCorporates (legal entity)',
             'query': f'site:opencorporates.com "{company}"',
             'url': build_query(f'site:opencorporates.com "{company}"')},
        ]

    # ── COLLEGE DORKS ───────────────────────────────────────────────
    if college:
        target = f'"{name}"' if name else f'"{username}"' if username else ''
        dorks += [
            {'category': 'Education',  'label': f'{target} "{college}" — College mention',
             'query': f'{target} "{college}"',
             'url': build_query(f'{target} "{college}"')},
            {'category': 'Education',  'label': f'{target} "{college}" alumni',
             'query': f'{target} "{college}" alumni OR graduate OR graduated',
             'url': build_query(f'{target} "{college}" alumni OR graduate')},
            {'category': 'Education',  'label': f'{target} site:{college.lower().replace(" ","")}.edu',
             'query': f'{target} site:{college.lower().replace(" ","")}.edu',
             'url': build_query(f'{target} site:{college.lower().replace(" ","")}.edu')},
            {'category': 'Education',  'label': f'"{college}" — Google Scholar publications',
             'query': f'{target} "{college}" site:scholar.google.com OR site:researchgate.net',
             'url': build_query(f'{target} "{college}" site:scholar.google.com')},
        ]

    # ── CROSS-PLATFORM BONUS DORKS ──────────────────────────────────
    if name or username:
        t = f'"{name}"' if name else f'"{username}"'
        dorks += [
            {'category': 'Dating',     'label': f'{t} — Dating site presence',
             'query': f'{t} site:tinder.com OR site:bumble.com OR site:okcupid.com OR site:pof.com',
             'url': build_query(f'{t} site:tinder.com OR site:bumble.com OR site:okcupid.com')},
            {'category': 'Gaming',     'label': f'{t} — Gaming platform profiles',
             'query': f'{t} site:steamcommunity.com OR site:psnprofiles.com OR site:xboxgamertag.com',
             'url': build_query(f'{t} site:steamcommunity.com OR site:psnprofiles.com')},
            {'category': 'Archives',   'label': f'{t} — Cached/deleted pages',
             'query': f'cache:{name.lower().replace(" ","") if name else username}.com OR {t} deleted OR removed',
             'url': f'https://web.archive.org/web/*/{name.lower().replace(" ","") if name else username}'},
        ]

    # Group by category for the UI
    categories = {}
    for d in dorks:
        cat = d.get('category', 'Other')
        categories.setdefault(cat, []).append(d)

    return {'dorks': dorks, 'categories': categories, 'total': len(dorks)}
