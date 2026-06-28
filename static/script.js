// ── MODE DEFINITIONS ─────────────────────────────────────────────
const MODES = {
  self_audit: {
    label: 'SELF AUDIT',
    modules: ['username_enum','social_media','email_intel','google_dork','gaming','name_intel','ip_intel'],
    color: 'var(--green)'
  },
  pentest: {
    label: 'SECURITY RESEARCH',
    modules: ['username_enum','social_media','email_intel','google_dork','company_lookup','ip_intel','name_intel'],
    color: 'var(--cyan)'
  },
  education: {
    label: 'EDUCATION',
    modules: ['google_dork','name_intel','company_lookup'],
    color: 'var(--purple)'
  },
  business: {
    label: 'BUSINESS INTEL',
    modules: ['email_intel','company_lookup','name_intel','google_dork'],
    color: 'var(--yellow)'
  }
};

const MODULE_INFO = {
  username_enum:  { label: 'Username Enumeration (352 sites)', icon: '◈' },
  social_media:   { label: 'Social Media + Public APIs',       icon: '◉' },
  email_intel:    { label: 'Email Intelligence',               icon: '✉' },
  google_dork:    { label: 'Google Dorking (34+ queries)',     icon: '⬡' },
  dating_apps:    { label: 'Dating Apps',                      icon: '♥' },
  gaming:         { label: 'Gaming Accounts',                  icon: '⚔' },
  company_lookup: { label: 'Company + DNS + Certs',            icon: '◼' },
  name_intel:     { label: 'Name Intelligence',                icon: '◎' },
  ip_intel:       { label: 'IP & Domain Intelligence',         icon: '⬢' },
};

let currentMode = null;
let scanData    = {};
let totalMods   = 0;
let doneMods    = 0;

// ── MODE GATE ────────────────────────────────────────────────────
function selectMode(mode) {
  currentMode = mode;
  const info  = MODES[mode];
  document.getElementById('modeGate').style.display  = 'none';
  document.getElementById('mainApp').style.display   = 'block';
  document.getElementById('modeBadge').textContent   = info.label;
  document.getElementById('modeBadge').style.color   = info.color;
  buildModuleList(info.modules);
  updateTerminal(`mode: ${info.label} — enter target parameters`);
}

function changeMode() {
  document.getElementById('modeGate').style.display = 'flex';
  document.getElementById('mainApp').style.display  = 'none';
  clearResults();
  currentMode = null;
}

function buildModuleList(modules) {
  const list = document.getElementById('moduleList');
  list.innerHTML = '<div class="module-label">ACTIVE MODULES FOR THIS MODE</div>';
  for (const key of Object.keys(MODULE_INFO)) {
    const active = modules.includes(key);
    const info   = MODULE_INFO[key];
    const el     = document.createElement('div');
    el.className = 'module-item';
    el.innerHTML = `<span class="m-dot ${active ? 'green' : 'dim'}"></span>
                    <span style="opacity:${active ? 1 : 0.35}">${info.label}</span>`;
    list.appendChild(el);
  }
}

// ── SCAN LOGIC ───────────────────────────────────────────────────
document.addEventListener('keydown', e => {
  if (e.key === 'Enter' && e.target.tagName === 'INPUT') startScan();
});

function getInputs() {
  return {
    mode:     currentMode,
    name:     document.getElementById('name').value.trim(),
    username: document.getElementById('username').value.trim(),
    email:    document.getElementById('email').value.trim(),
    company:  document.getElementById('company').value.trim(),
    college:  document.getElementById('college').value.trim(),
  };
}

function updateTerminal(text) {
  document.getElementById('termCmd').textContent = text;
}

function startScan() {
  const inputs = getInputs();
  if (!inputs.name && !inputs.username && !inputs.email && !inputs.company && !inputs.college) {
    ['name','username','email','company','college'].forEach(id => {
      const el = document.getElementById(id);
      el.style.borderColor = '#ff4444';
      setTimeout(() => el.style.borderColor = '', 1500);
    });
    return;
  }

  scanData = {}; doneMods = 0;
  const allowedMods = MODES[currentMode]?.modules || [];
  totalMods = allowedMods.length;

  document.getElementById('idleScreen').style.display     = 'none';
  document.getElementById('scanProgress').style.display   = 'block';
  document.getElementById('resultsContainer').innerHTML   = '';
  document.getElementById('resultsFooter').style.display  = 'none';

  const btn = document.getElementById('scanBtn');
  btn.disabled = true;
  btn.querySelector('.btn-text').textContent = 'SCANNING...';

  const target = inputs.name || inputs.username || inputs.email;
  updateTerminal(`[${MODES[currentMode].label}] scanning: ${target}`);
  initModuleStatuses(allowedMods);

  fetch('/scan', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(inputs)
  }).then(res => {
    const reader  = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    function read() {
      reader.read().then(({ done, value }) => {
        if (done) { onScanComplete(); return; }
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop();
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try { handleUpdate(JSON.parse(line.slice(6))); } catch {}
          }
        }
        read();
      });
    }
    read();
  }).catch(() => onScanComplete());
}

function initModuleStatuses(allowed) {
  const grid = document.getElementById('activeModules');
  grid.innerHTML = '';
  for (const key of allowed) {
    const info = MODULE_INFO[key] || { label: key };
    const el   = document.createElement('div');
    el.className = 'mod-status waiting';
    el.id = `mod-${key}`;
    el.innerHTML = `<span class="mod-dot">○</span><span>${info.label}</span>`;
    grid.appendChild(el);
  }
}

function handleUpdate({ module, status, results }) {
  if (module === 'done') return;
  const modEl = document.getElementById(`mod-${module}`);
  const info  = MODULE_INFO[module] || { label: module };

  if (status === 'running') {
    if (modEl) { modEl.className = 'mod-status running'; modEl.innerHTML = `<span class="mod-dot">◌</span><span>${info.label}</span>`; }
    updateTerminal(`running: ${info.label}...`);
  } else if (status === 'done') {
    doneMods++;
    scanData[module] = results;
    if (modEl) { modEl.className = 'mod-status done'; modEl.innerHTML = `<span class="mod-dot">◉</span><span>${info.label}</span>`; }
    const pct = Math.round((doneMods / totalMods) * 100);
    document.getElementById('progressFill').style.width = pct + '%';
    document.getElementById('progCount').textContent = `${doneMods} / ${totalMods} modules`;
    renderCard(module, results);
  }
}

function onScanComplete() {
  const btn = document.getElementById('scanBtn');
  btn.disabled = false;
  btn.querySelector('.btn-text').textContent = 'INITIATE SCAN';
  document.getElementById('progressFill').style.width = '100%';
  document.getElementById('resultsFooter').style.display = 'flex';
  document.getElementById('resultSummary').textContent = `${doneMods} modules · ${new Date().toLocaleTimeString()}`;
  updateTerminal(`scan complete — ${doneMods} modules · ${new Date().toLocaleTimeString()}`);
}

// ── HELPERS ──────────────────────────────────────────────────────
const pf   = (k, v) => (v || v === 0) ? `<div><span style="color:var(--text-muted)">${k}:</span> <span style="color:var(--text)">${v}</span></div>` : '';
const lnk  = (href, label) => `<a class="pf-link" href="${href}" target="_blank" rel="noopener">↗ ${label}</a>`;
const bdg  = (text, type='found') => `<span class="card-badge badge-${type}">${text}</span>`;

function toggleCard(module) {
  const body   = document.getElementById(`body-${module}`);
  const toggle = document.getElementById(`toggle-${module}`);
  body.classList.toggle('collapsed');
  toggle.textContent = body.classList.contains('collapsed') ? '▸' : '▾';
}

// ── CARD ROUTER ──────────────────────────────────────────────────
function renderCard(module, data) {
  const container = document.getElementById('resultsContainer');
  const card = document.createElement('div');
  card.className = 'result-card'; card.id = `card-${module}`;
  const info = MODULE_INFO[module] || { icon: '◈', label: module };
  let [badgeHTML, bodyHTML] = ['', ''];

  switch (module) {
    case 'username_enum':  [badgeHTML, bodyHTML] = renderUsernameEnum(data);      break;
    case 'social_media':   [badgeHTML, bodyHTML] = renderSocialMedia(data);       break;
    case 'email_intel':    [badgeHTML, bodyHTML] = renderEmailIntel(data);        break;
    case 'google_dork':    [badgeHTML, bodyHTML] = renderGoogleDork(data);        break;
    case 'dating_apps':    [badgeHTML, bodyHTML] = renderPlatformList(data.platforms||[]); break;
    case 'gaming':         [badgeHTML, bodyHTML] = renderPlatformList(data.platforms||[]); break;
    case 'company_lookup': [badgeHTML, bodyHTML] = renderCompanyLookup(data);     break;
    case 'name_intel':     [badgeHTML, bodyHTML] = renderNameIntel(data);         break;
    case 'ip_intel':       [badgeHTML, bodyHTML] = renderIpIntel(data);           break;
    default:               badgeHTML = bdg('DONE'); bodyHTML = `<pre style="font-family:var(--mono);font-size:10px;color:var(--text-dim);white-space:pre-wrap">${JSON.stringify(data,null,2)}</pre>`;
  }

  card.innerHTML = `
    <div class="card-header" onclick="toggleCard('${module}')">
      <span class="card-icon">${info.icon}</span>
      <span class="card-title">${info.label}</span>
      ${badgeHTML}
      <span class="card-toggle" id="toggle-${module}">▾</span>
    </div>
    <div class="card-body" id="body-${module}">${bodyHTML}</div>`;
  container.appendChild(card);
}

// ── RENDERERS ────────────────────────────────────────────────────

function renderUsernameEnum(data) {
  const found    = data.found    || [];
  const notFound = data.not_found|| [];
  const badge    = bdg(found.length > 0 ? `${found.length} FOUND` : 'NONE', found.length > 0 ? 'found' : 'none');
  const grid     = found.map(f => `<a class="found-item" href="${f.url}" target="_blank" rel="noopener"><span class="fi-dot">●</span>${f.site}</a>`).join('');
  return [badge, `
    <div class="username-stats">
      <div class="stat-box"><span class="stat-num">${found.length}</span><span class="stat-label">FOUND</span></div>
      <div class="stat-box"><span class="stat-num red">${notFound.length}</span><span class="stat-label">NOT FOUND</span></div>
      <div class="stat-box"><span class="stat-num cyan">${data.total||0}</span><span class="stat-label">CHECKED</span></div>
    </div>
    <div class="section-label">● CONFIRMED ACCOUNTS</div>
    <div class="found-grid">${grid || '<span style="color:var(--text-muted);font-family:var(--mono);font-size:12px">No accounts found.</span>'}</div>`];
}

function renderSocialMedia(data) {
  const platforms = data.platforms || [];
  const confirmed = platforms.filter(p => p.found && !p.manual);
  const badge     = bdg(`${confirmed.length} CONFIRMED`, confirmed.length > 0 ? 'found' : 'partial');
  let body = '<div class="platform-grid">';
  for (const p of platforms) {
    const manual  = p.manual ? `<span class="manual-badge">MANUAL</span>` : '';
    const avatar  = (p.data?.avatar||p.data?.icon_img) ? `<img class="avatar-small" src="${p.data?.avatar||p.data?.icon_img}" alt="" onerror="this.style.display='none'">` : '';
    let content   = '';
    if (p.platform === 'GitHub (Name Search)' && p.data?.matches) {
      content = p.data.matches.map(m => `<a class="gh-match" href="${m.url}" target="_blank" rel="noopener"><img class="gh-avatar" src="${m.avatar}" alt=""><span class="gh-login">${m.login}</span></a>`).join('');
    } else if (p.platform === 'Keybase' && p.found) {
      const proofs = (p.data?.identity_proofs||'').split(', ').filter(Boolean);
      content = `${pf('Name',p.data?.full_name)}${pf('Location',p.data?.location)}${pf('Bio',p.data?.bio)}<div style="margin-top:6px">${proofs.map(pr=>`<span class="proof-tag">${pr}</span>`).join('')}</div>`;
    } else {
      const skip = ['avatar','icon_img','matches'];
      content = Object.entries(p.data||{}).filter(([k,v])=>!skip.includes(k)&&v!==''&&v!==false&&v!==0).map(([k,v])=>pf(k.replace(/_/g,' '),v)).join('');
    }
    const linkHTML = p.url ? lnk(p.url,'View Profile') : '';
    body += `<div class="platform-card ${p.found?'found':'not-found'}">
      <div class="pf-header"><span class="${p.found&&!p.manual?'pf-status-found':'pf-status-not'}">${p.found&&!p.manual?'●':'○'}</span><span class="pf-name">${p.platform}</span>${manual}${avatar}</div>
      <div class="pf-data">${content}</div>
      <div style="display:flex;gap:6px;margin-top:8px;flex-wrap:wrap">${linkHTML}</div></div>`;
  }
  return [badge, body + '</div>'];
}

function renderEmailIntel(data) {
  const checks = data.checks || [];
  const found  = checks.filter(c => c.found).length;
  const badge  = bdg(`${found} RESULTS`, found > 0 ? 'found' : 'partial');
  let body = '<div class="email-check-grid">';
  for (const c of checks) {
    let content = '';
    if (c.data?.email_guesses) {
      content = `<div class="section-label" style="margin-top:0">EMAIL FORMAT GUESSES</div>
        <div class="email-guesses">${c.data.email_guesses.map(e=>`<span class="email-guess">${e}</span>`).join('')}</div>
        ${pf('Domain',c.data.guessed_domain)}<div style="margin-top:6px;font-size:10px;color:var(--text-muted)">Verify at: <a href="https://email-checker.net" target="_blank" style="color:var(--cyan)">email-checker.net ↗</a></div>`;
    } else if (c.data?.breach_count !== undefined) {
      content = `<div style="color:${c.data.breach_count>0?'var(--red)':'var(--green)'};font-family:var(--mono);font-size:24px;font-weight:700;margin-bottom:8px">${c.data.breach_count} BREACH${c.data.breach_count!==1?'ES':''} FOUND</div>
        ${pf('Services',c.data.breaches)}${pf('Data Exposed',c.data.data_types_exposed)}${pf('Most Recent',c.data.most_recent)}
        ${c.data.note?`<div style="color:var(--text-muted);font-size:11px;margin-top:4px">${c.data.note}</div>`:''}`;
    } else if (c.data?.mx_records !== undefined) {
      content = `${pf('Domain',c.data?.domain)}${pf('Email Provider',c.data?.email_provider)}${c.data?.mx_records?`<div class="mono-data">${c.data.mx_records}</div>`:''}${pf('SPF',c.data?.spf_record)}${pf('Valid',c.data?.domain_valid?'✅ Yes':'❌ No')}`;
    } else {
      content = Object.entries(c.data||{}).filter(([,v])=>v).map(([k,v])=>pf(k.replace(/_/g,' '),Array.isArray(v)?v.join(', '):v)).join('');
    }
    const linkHTML = c.url ? lnk(c.url,'Open') : '';
    body += `<div class="email-check"><div class="ec-header"><span class="${c.found?'pf-status-found':'pf-status-not'}">${c.found?'●':'○'}</span><span class="ec-service">${c.service}</span></div><div class="pf-data">${content}</div>${linkHTML}</div>`;
  }
  return [badge, body + '</div>'];
}

function renderGoogleDork(data) {
  const total     = data.total || 0;
  const badge     = bdg(`${total} QUERIES`, 'found');
  const catColors = { Identity:'var(--green)',Documents:'var(--cyan)',Contact:'var(--yellow)',Developer:'var(--purple)',Media:'#f472b6',Archives:'var(--text-dim)',Leaks:'var(--red)',Username:'var(--green)',Email:'var(--cyan)',Company:'#fb923c',Education:'#34d399',Dating:'#f472b6',Gaming:'var(--purple)' };
  let body = '';
  for (const [cat, dorks] of Object.entries(data.categories||{})) {
    const color = catColors[cat] || 'var(--text-dim)';
    body += `<div class="dork-category">
      <div class="dork-cat-label" style="color:${color}">${cat}<span class="dork-cat-badge">${dorks.length}</span></div>
      <div class="dork-grid">${dorks.map(d=>`<a class="dork-item" href="${d.url}" target="_blank" rel="noopener"><span class="dork-icon" style="color:${color}">⬡</span><span class="dork-label">${d.label}</span><span class="dork-arrow">↗</span></a>`).join('')}</div></div>`;
  }
  return [badge, body];
}

function renderPlatformList(platforms) {
  const found = platforms.filter(p => p.found && !p.manual).length;
  const badge = bdg(`${found} FOUND`, found > 0 ? 'found' : 'partial');
  let body    = '<div class="platform-grid">';
  for (const p of platforms) {
    const manual  = p.manual ? `<span class="manual-badge">GOOGLE DORK</span>` : '';
    const avatar  = p.data?.avatar ? `<img class="avatar-small" src="${p.data.avatar}" alt="" onerror="this.style.display='none'">` : '';
    const skip    = ['avatar','skin_url','head_url','namemc_url','games_url','friends_url'];
    const content = Object.entries(p.data||{}).filter(([k,v])=>!skip.includes(k)&&v!==''&&v!==false).map(([k,v])=>pf(k.replace(/_/g,' '),v===true?'✅ Yes':v)).join('');
    const links   = [p.url?lnk(p.url,'Open Profile'):'', p.data?.namemc_url?lnk(p.data.namemc_url,'NameMC'):''].filter(Boolean).join('');
    body += `<div class="platform-card ${p.found?'found':'not-found'}">
      <div class="pf-header"><span class="${p.found&&!p.manual?'pf-status-found':'pf-status-not'}">${p.found&&!p.manual?'●':'○'}</span><span class="pf-name">${p.platform}</span>${manual}${avatar}</div>
      <div class="pf-data">${content}</div>
      <div style="display:flex;gap:6px;margin-top:8px;flex-wrap:wrap">${links}</div></div>`;
  }
  return [badge, body + '</div>'];
}

function renderCompanyLookup(data) {
  const checks = data.checks || [];
  const badge  = bdg(`${checks.filter(c=>c.found).length} SOURCES`, 'found');
  let body = '';
  for (const c of checks) {
    let content = '';
    if (c.service?.includes('Certificate') && c.data?.subdomains) {
      content = `${pf('Total Certs',c.data.total_certs_found)}<div class="section-label" style="margin-top:8px">SUBDOMAINS</div><div class="subdomain-grid">${c.data.subdomains.map(s=>`<span class="subdomain-item">${s}</span>`).join('')}</div>`;
    } else if (c.service?.includes('DNS')) {
      content = `${pf('IP',c.data?.ip_addresses)}${pf('Mail Provider',c.data?.email_provider)}${pf('Hosting',c.data?.hosting_hint)}${pf('Nameservers',c.data?.nameservers)}${c.data?.spf_record?`<div class="mono-data">${c.data.spf_record}</div>`:''}${c.data?.dmarc_record?`<div class="mono-data">${c.data.dmarc_record}</div>`:''}`;
    } else if (c.service?.includes('Wayback')) {
      content = `${pf('Snapshot',c.data?.timestamp)}${c.data?.closest_snapshot?lnk(c.data.closest_snapshot,'View Snapshot'):''}${c.data?.all_snapshots?lnk(c.data.all_snapshots,'All Snapshots'):''}`;
    } else if (c.data?.matches) {
      content = c.data.matches.map(m=>`<div class="wiki-match"><div class="wiki-title">${m.label||m.title}${m.id?` <span style="color:var(--text-muted);font-size:10px">${m.id}</span>`:''}</div><div class="wiki-snippet">${m.description||m.snippet||''}</div>${lnk(m.url,'Open ↗')}</div>`).join('');
    } else if (c.service?.includes('Clearbit') && c.found) {
      const logo  = c.data?.logo?`<img src="${c.data.logo}" style="height:32px;margin-bottom:10px;border-radius:4px" alt="">`:''
      const links = ['website','linkedin','crunchbase','twitter'].filter(k=>c.data?.[k]).map(k=>lnk(c.data[k],k[0].toUpperCase()+k.slice(1))).join('');
      content = `${logo}${pf('Name',c.data?.name)}${pf('Domain',c.data?.domain)}<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px">${links}</div>`;
    } else if (c.service === 'Manual Research Links') {
      content = `<div style="display:flex;gap:6px;flex-wrap:wrap">${Object.entries(c.data||{}).filter(([,v])=>v?.startsWith('http')).map(([k,v])=>lnk(v,k.replace(/_/g,' '))).join('')}</div>`;
    } else {
      content = Object.entries(c.data||{}).filter(([,v])=>v).map(([k,v])=>Array.isArray(v)?pf(k.replace(/_/g,' '),v.join(', ')):pf(k.replace(/_/g,' '),v)).join('');
    }
    const linkHTML = c.url ? lnk(c.url,'Open') : '';
    body += `<div class="email-check" style="margin-bottom:12px"><div class="ec-header"><span class="${c.found?'pf-status-found':'pf-status-not'}">${c.found?'●':'○'}</span><span class="ec-service">${c.service}</span></div><div class="pf-data">${content}</div>${linkHTML}</div>`;
  }
  return [bdg(`${checks.length} SOURCES`,'found'), body];
}

function renderNameIntel(data) {
  const checks = data.checks || [];
  const found  = checks.filter(c => c.found);
  const badge  = bdg(`${found.length} RESULTS`, found.length > 0 ? 'found' : 'partial');
  let body = '<div class="name-intel-grid">';
  for (const c of checks) {
    if (c.service?.includes('University') && c.data?.universities) {
      body += `</div><div class="section-label">UNIVERSITY MATCHES</div><div class="platform-grid">`;
      for (const u of c.data.universities) {
        body += `<div class="platform-card found"><div class="pf-header"><span class="pf-status-found">●</span><span class="pf-name">${u.name}</span></div><div class="pf-data">${pf('Country',u.country)}${pf('Domain',u.domains)}${u.web_page?lnk(u.web_page,'Visit Website'):''}</div></div>`;
      }
      body += `</div><div class="name-intel-grid">`;
      continue;
    }
    const d = c.data || {};
    let cardContent = '';
    if (d.gender) {
      cardContent = `<div class="ni-label">GENDER</div><div class="ni-value">${d.gender}</div>${pf('Probability',d.probability)}${pf('Sample',d.sample_size)}`;
    } else if (d.predicted_age) {
      cardContent = `<div class="ni-label">PREDICTED AGE</div><div class="ni-value">${d.predicted_age}</div>${pf('Sample',d.sample_size)}`;
    } else if (d.top_nationalities) {
      cardContent = `<div class="ni-label">LIKELY NATIONALITY</div><div class="ni-value" style="font-size:16px">${d.most_likely}</div>${pf('Confidence',d.confidence)}<div style="font-size:10px;color:var(--text-dim);margin-top:4px">${d.top_nationalities}</div>`;
    } else {
      cardContent = Object.entries(d).filter(([,v])=>v).map(([k,v])=>pf(k.replace(/_/g,' '),v)).join('');
    }
    if (d.note) cardContent += `<div style="color:var(--text-muted);font-size:10px;margin-top:8px">${d.note}</div>`;
    body += `<div class="name-intel-card"><div class="ec-header"><span class="${c.found?'pf-status-found':'pf-status-not'}">${c.found?'●':'○'}</span><span class="ec-service" style="font-size:11px">${c.service}</span></div>${cardContent}</div>`;
  }
  return [badge, body + '</div>'];
}

function renderIpIntel(data) {
  const checks = data.checks || [];
  const found  = checks.filter(c => c.found).length;
  const badge  = bdg(`${found} RESULTS`, found > 0 ? 'found' : 'partial');
  let body = '<div class="ip-grid">';
  for (const c of checks) {
    const d = c.data || {};
    let content = Object.entries(d).filter(([k,v])=>v && k !== 'map_link').map(([k,v])=>pf(k.replace(/_/g,' '),v)).join('');
    if (d.map_link) content += lnk(d.map_link,'View on Map');
    body += `<div class="platform-card ${c.found?'found':'not-found'}"><div class="pf-header"><span class="${c.found?'pf-status-found':'pf-status-not'}">${c.found?'●':'○'}</span><span class="pf-name">${c.service}</span></div><div class="pf-data">${content}</div></div>`;
  }
  return [badge, body + '</div>'];
}

// ── EXPORT ───────────────────────────────────────────────────────
function exportJSON() {
  const blob = new Blob([JSON.stringify({mode:currentMode, scan:scanData},null,2)],{type:'application/json'});
  const a = Object.assign(document.createElement('a'),{href:URL.createObjectURL(blob),download:`osint-${Date.now()}.json`});
  a.click(); URL.revokeObjectURL(a.href);
}

function exportMarkdown() {
  const modeLabel = MODES[currentMode]?.label || currentMode;
  let md = `# OSINT Intelligence Report\n**Mode:** ${modeLabel}\n**Generated:** ${new Date().toLocaleString()}\n\n---\n\n`;
  for (const [module, data] of Object.entries(scanData)) {
    const info = MODULE_INFO[module] || { label: module, icon: '◈' };
    md += `## ${info.icon} ${info.label}\n\n`;
    if (module === 'username_enum') {
      md += `**Found:** ${(data.found||[]).length} / ${data.total} sites\n\n`;
      md += (data.found||[]).map(f=>`- [${f.site}](${f.url})`).join('\n') + '\n\n';
    } else if (module === 'google_dork') {
      for (const [cat, dorks] of Object.entries(data.categories||{})) {
        md += `### ${cat}\n${dorks.map(d=>`- [${d.label}](${d.url})`).join('\n')}\n\n`;
      }
    } else {
      md += '```json\n' + JSON.stringify(data,null,2) + '\n```\n\n';
    }
    md += '---\n\n';
  }
  const blob = new Blob([md],{type:'text/markdown'});
  const a = Object.assign(document.createElement('a'),{href:URL.createObjectURL(blob),download:`osint-report-${Date.now()}.md`});
  a.click(); URL.revokeObjectURL(a.href);
}

function clearResults() {
  document.getElementById('resultsContainer').innerHTML = '';
  document.getElementById('idleScreen').style.display  = 'flex';
  document.getElementById('scanProgress').style.display= 'none';
  document.getElementById('resultsFooter').style.display='none';
  scanData = {};
  updateTerminal('awaiting target parameters...');
}
