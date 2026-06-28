import json
import asyncio
import os
from flask import Flask, render_template, request, Response, stream_with_context
from modules.username_enum import check_username
from modules.social_media import check_social_media
from modules.email_intel import check_email
from modules.google_dork import generate_dorks
from modules.dating_apps import check_dating_apps
from modules.gaming import check_gaming
from modules.company_lookup import check_company
from modules.name_intel import check_name_intel
from modules.ip_intel import check_ip_intel

app = Flask(__name__)

# Modules allowed per mode
MODE_MODULES = {
    'self_audit': ['username_enum', 'social_media', 'email_intel', 'google_dork',
                   'gaming', 'name_intel', 'ip_intel'],
    'pentest':    ['username_enum', 'social_media', 'email_intel', 'google_dork',
                   'company_lookup', 'ip_intel', 'name_intel'],
    'education':  ['google_dork', 'name_intel', 'company_lookup'],
    'business':   ['email_intel', 'company_lookup', 'name_intel', 'google_dork'],
}

def send(module, status, results):
    payload = json.dumps({'module': module, 'status': status, 'results': results}, default=str)
    return f"data: {payload}\n\n"

@app.route('/')
def index():
    api_status = {
        'hibp':       bool(os.environ.get('HIBP_API_KEY')),
        'hunter':     bool(os.environ.get('HUNTER_API_KEY')),
        'google_cse': bool(os.environ.get('GOOGLE_CSE_KEY') and os.environ.get('GOOGLE_CSE_CX')),
    }
    return render_template('index.html', api_status=api_status)

@app.route('/scan', methods=['POST'])
def scan():
    data     = request.get_json()
    mode     = data.get('mode', 'self_audit')
    name     = data.get('name', '').strip()
    username = data.get('username', '').strip()
    email    = data.get('email', '').strip()
    company  = data.get('company', '').strip()
    college  = data.get('college', '').strip()
    allowed  = MODE_MODULES.get(mode, MODE_MODULES['self_audit'])

    def generate():
        if 'username_enum' in allowed and username:
            yield send('username_enum', 'running', {})
            yield send('username_enum', 'done', asyncio.run(check_username(username)))

        if 'social_media' in allowed and (username or name):
            yield send('social_media', 'running', {})
            yield send('social_media', 'done', asyncio.run(check_social_media(username, name)))

        if 'email_intel' in allowed and (email or (name and company)):
            yield send('email_intel', 'running', {})
            yield send('email_intel', 'done', asyncio.run(check_email(email, name, company)))

        if 'google_dork' in allowed and (name or username or email or company or college):
            yield send('google_dork', 'running', {})
            yield send('google_dork', 'done', generate_dorks(name, username, email, company, college))

        if 'dating_apps' in allowed and (username or name):
            yield send('dating_apps', 'running', {})
            yield send('dating_apps', 'done', asyncio.run(check_dating_apps(username, name)))

        if 'gaming' in allowed and username:
            yield send('gaming', 'running', {})
            yield send('gaming', 'done', asyncio.run(check_gaming(username)))

        if 'company_lookup' in allowed and (company or college or name):
            yield send('company_lookup', 'running', {})
            yield send('company_lookup', 'done', asyncio.run(check_company(company, college, name)))

        if 'name_intel' in allowed and (name or college):
            yield send('name_intel', 'running', {})
            yield send('name_intel', 'done', asyncio.run(check_name_intel(name, college)))

        if 'ip_intel' in allowed and (email or company):
            yield send('ip_intel', 'running', {})
            yield send('ip_intel', 'done', asyncio.run(check_ip_intel(email, company)))

        yield send('done', 'complete', {})

    return Response(stream_with_context(generate()),
                    mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})

if __name__ == '__main__':
    print("\n  ◈  OSINT Intel — Final Build")
    print("  →  http://localhost:5000\n")
    for key, label in [('HIBP_API_KEY','HIBP'),('HUNTER_API_KEY','Hunter.io'),('GOOGLE_CSE_KEY','Google CSE')]:
        print(f"     {label}: {'✅ set' if os.environ.get(key) else '⚠️  not set (optional)'}")
    print()
    app.run(debug=False, threaded=True, host='0.0.0.0', port=5000)
