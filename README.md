# ◈ OSINT Intel — Final Build

A full-stack open-source intelligence platform built with Python (Flask) + Vanilla JS.
352 sites, 9 modules, 4 use-case modes, live streaming results.

---

## ⚡ Quick Start

```bash
pip install flask httpx
python app.py
# → http://localhost:5000
```

---

## 🔐 Four Modes (select on launch)

| Mode | Who it's for | Modules unlocked |
|---|---|---|
| **Self Audit** | Find your own digital footprint | Username enum, Social, Email, Gaming, Name Intel, IP Intel, Dorks |
| **Security Research** | Pen testers with written authorization | Username enum, Social, Email, Company, DNS, Certs, IP Intel, Dorks |
| **Education** | Learning OSINT concepts | Google Dorking, Company Lookup, Name Intel |
| **Business Intel** | Company research & due diligence | Email Intel, Company Lookup, Name Intel, Dorks |

---

## 🧩 All 9 Modules

| Module | APIs Used | What you get |
|---|---|---|
| **Username Enum** | 352 site checks (async) | Every platform the username appears on |
| **Social Media** | GitHub API, Reddit API, HackerNews API, Keybase API, NPM, PyPI | Full profiles with bio/karma/orgs/identity proofs |
| **Email Intel** | Gravatar, HIBP, Cloudflare DoH (MX/SPF), Hunter.io (optional) | Breach count, linked accounts, email format guesses, domain validation |
| **Google Dorking** | Google Search (34 queries, 13 categories) | Identity, Documents, Leaks, Social, Developer, Company, Education links |
| **Dating Apps** | Badoo, OkCupid, POF + Google dork fallback | Profile existence checks |
| **Gaming** | Steam XML, Roblox API, Mojang API, Chess.com API, Lichess API, PSN Profiles, Xbox | Full gaming stats, ratings, UUIDs |
| **Company + DNS** | Clearbit, Cloudflare DoH, crt.sh, Wayback Machine, Wikipedia, Wikidata | Domain intel, subdomains, mail provider, SPF/DMARC, snapshots |
| **Name Intel** | genderize.io, agify.io, nationalize.io, HipoLabs University API | Gender/age/nationality prediction, university database matches |
| **IP Intel** | ip-api.com, ipapi.co, Cloudflare DoH (PTR) | Geolocation, ISP, ASN, timezone, currency, calling code, reverse DNS |

All APIs above are **free with no key required**.

---

## 🔑 Optional Keys — Unlock More

```bash
export HIBP_API_KEY=...       # haveibeenpwned.com/API/Key  → full breach data
export HUNTER_API_KEY=...     # hunter.io/api               → verified email formats
export GOOGLE_CSE_KEY=...     # developers.google.com/custom-search → structured search
export GOOGLE_CSE_CX=...      # (same page — your search engine ID)
python app.py
```

The UI shows which keys are active (● = active, ○ = not set).

---

## 📁 File Structure

```
osint-tool/
├── app.py                    # Flask app + SSE streaming + mode access control
├── requirements.txt          # flask, httpx
├── modules/
│   ├── headers.py            # Rotating browser user agents
│   ├── username_enum.py      # 352-site async checker, retry + false-positive filter
│   ├── social_media.py       # GitHub / Reddit / HN / Keybase / NPM / PyPI APIs
│   ├── email_intel.py        # Gravatar / HIBP / DNS-MX / email format guesser
│   ├── google_dork.py        # 34 dorks across 13 categories
│   ├── dating_apps.py        # Badoo / OkCupid / POF + dork fallbacks
│   ├── gaming.py             # Steam / Roblox / Minecraft / Chess / Lichess
│   ├── company_lookup.py     # Clearbit / DNS / crt.sh / Wayback / Wikipedia
│   ├── name_intel.py         # genderize / agify / nationalize / university DB
│   └── ip_intel.py           # ip-api / ipapi.co / reverse DNS
├── data/
│   └── sites.json            # 352 sites for username enumeration
├── templates/
│   └── index.html            # Mode gate + dark terminal UI
└── static/
    ├── style.css             # Full dark hacker aesthetic
    └── script.js             # SSE live streaming, all renderers, JSON+MD export
```

---

## 📤 Export

After every scan two buttons appear:
- **⬇ JSON** — raw structured data from all modules
- **⬇ Report** — formatted Markdown with all clickable links

---

## ⚠️ Legal Notice

This tool uses only public APIs and legal data sources. No ToS violations.
- No authenticated platform scraping
- No bypassing of login walls
- All DNS/certificate data is public infrastructure
- Mode gate requires users to declare their authorized use case

**Only scan yourself or systems/people you have explicit written permission to investigate.**

