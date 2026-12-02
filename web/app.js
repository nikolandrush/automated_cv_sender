const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

const state = { health: null, companies: [], vacancies: [], applications: [], resumes: [], sources: [], verification: null, observability: null, agent: null, notifications: [] };

async function api(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let detail = await response.text();
    try { detail = JSON.parse(detail).detail || detail; } catch (_) { /* plain text */ }
    throw new Error(`${response.status}: ${detail}`);
  }
  return response.status === 204 ? null : response.json();
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));
}
function metric(label, value, detail = '') { return `<div class="metric"><span class="eyebrow">${escapeHtml(label)}</span><span class="metric-value">${escapeHtml(value)}</span><span class="muted">${escapeHtml(detail)}</span></div>`; }
function empty(message) { return `<div class="empty">${escapeHtml(message)}</div>`; }
function setApiStatus(online, detail = '') {
  const element = $('#api-status');
  element.textContent = online ? 'API online' : 'API unavailable';
  element.className = `status-pill ${online ? 'ok' : 'blocked'}`;
  if (detail) element.title = detail;
  $('#connection-note').textContent = online ? 'Connected to the application API' : `Backend unavailable${detail ? ` · ${detail}` : ''}`;
}

function renderVacancyTable(items, target) {
  $(target).innerHTML = items.length ? `<table><thead><tr><th>Role</th><th>Company</th><th>Status</th><th>ID</th></tr></thead><tbody>${items.map((vacancy) => { const company = state.companies.find((item) => item.id === vacancy.company_id); return `<tr><td>${escapeHtml(vacancy.role_title)}</td><td>${escapeHtml(company?.name || `Company #${vacancy.company_id}`)}</td><td><span class="tag">${escapeHtml(vacancy.status)}</span></td><td>${escapeHtml(vacancy.id)}</td></tr>`; }).join('')}</tbody></table>` : empty('No vacancies yet.');
}
function renderVacancyCards() {
  $('#vacancies-list').innerHTML = state.vacancies.length ? state.vacancies.map((vacancy) => { const company = state.companies.find((item) => item.id === vacancy.company_id); return `<article class="card"><h3>${escapeHtml(vacancy.role_title)}</h3><p>${escapeHtml(company?.name || `Company #${vacancy.company_id}`)}</p><p><span class="tag">${escapeHtml(vacancy.status)}</span> · vacancy #${escapeHtml(vacancy.id)}</p><p>${escapeHtml(vacancy.location || vacancy.work_format || 'Location not specified')}</p></article>`; }).join('') : empty('No vacancies yet. Create one or import a posting.');
}
function renderApplications() {
  $('#applications-list').innerHTML = state.applications.length ? state.applications.map((application) => { const vacancy = state.vacancies.find((item) => item.id === application.vacancy_id); return `<article class="card"><h3>${escapeHtml(vacancy?.role_title || `Vacancy #${application.vacancy_id}`)}</h3><p><span class="tag">${escapeHtml(application.status)}</span> · application #${escapeHtml(application.id)}</p><p>${escapeHtml(application.submission_platform || 'Platform not specified')}</p><p>${escapeHtml(application.notes || 'No notes')}</p></article>`; }).join('') : empty('No applications recorded yet.');
}
function renderResumes() {
  const html = state.resumes.length ? state.resumes.map((resume) => `<article class="card"><h3>${escapeHtml(resume.name)}</h3><p>${escapeHtml(resume.slug)}</p><p>${escapeHtml(resume.status)} · profile #${escapeHtml(resume.id)}</p><p>${escapeHtml((resume.target_titles || []).join(', ') || 'No target titles')}</p></article>`).join('') : empty('No resume profiles loaded. Run the seed script after migrations.');
  $('#resumes-list').innerHTML = html;
  $('#resumes-preview').innerHTML = state.resumes.length ? state.resumes.slice(0, 5).map((resume) => `<div class="list-item"><strong>${escapeHtml(resume.name)}</strong><small>${escapeHtml(resume.slug)} · ${escapeHtml(resume.status)}</small></div>`).join('') : empty('No resume profiles loaded.');
  $('#resume-profile-select').innerHTML = state.resumes.length ? state.resumes.map((resume) => `<option value="${escapeHtml(resume.id)}">${escapeHtml(resume.name)}</option>`).join('') : '<option value="">Load profiles first</option>';
  $('#resume-vacancy-select').innerHTML = '<option value="">No vacancy context</option>' + state.vacancies.map((vacancy) => `<option value="${escapeHtml(vacancy.id)}">${escapeHtml(vacancy.role_title)} (#${escapeHtml(vacancy.id)})</option>`).join('');
}
function renderSources() {
  $('#sources-list').innerHTML = state.sources.length ? state.sources.map((source) => `<article class="card"><h3>${escapeHtml(source.name)}</h3><p>${escapeHtml(source.base_url || 'URL not configured')}</p><p><span class="tag">${source.enabled ? 'enabled' : 'disabled'}</span> · ${escapeHtml(source.collection_method)}</p><p>Priority ${escapeHtml(source.priority)}</p></article>`).join('') : empty('No job sources configured.');
}
function renderVerification() {
  const observability = state.observability || {};
  const checks = state.verification?.checks || [];
  $('#verification').innerHTML = `<div class="list-item"><strong>Runtime</strong><small>${escapeHtml(observability.runtime || 'unknown')} · ${escapeHtml(observability.database || 'unknown')} · telemetry ${observability.telemetry_enabled ? 'enabled' : 'disabled'}</small></div>` + (observability.jaeger_ui ? `<div class="list-item"><strong>Jaeger</strong><small><a href="${escapeHtml(observability.jaeger_ui)}" target="_blank" rel="noreferrer">Open tracing UI</a></small></div>` : '') + checks.map((item) => `<div class="list-item"><strong>${escapeHtml(item.name)}</strong><small>${escapeHtml(item.status)}${item.detail ? ` · ${escapeHtml(item.detail)}` : ''}</small></div>`).join('');
}
function renderAgent() {
  const agent = state.agent || {};
  const latest = agent.latest_run;
  $('#agent-summary').textContent = agent.enabled ? `Enabled · every ${agent.poll_interval_minutes} minutes · pending notifications: ${agent.pending_notifications}` : `Disabled · manual cycle available · pending notifications: ${agent.pending_notifications ?? 0}`;
  $('#agent-notifications').innerHTML = state.notifications.length ? state.notifications.map((item) => `<div class="list-item"><strong>${escapeHtml(item.title)}</strong><small>${escapeHtml(item.body)} · ${escapeHtml(item.status)}</small></div>`).join('') : `<div class="list-item"><strong>No pending notifications</strong><small>${latest ? `Last run #${escapeHtml(latest.id)}: ${escapeHtml(latest.status)}` : 'No agent run recorded yet.'}</small></div>`;
}
function renderAll() {
  $('#metrics').innerHTML = [metric('COMPANIES', state.companies.length), metric('VACANCIES', state.vacancies.length), metric('APPLICATIONS', state.applications.length), metric('RESUME PROFILES', state.resumes.length)].join('');
  renderVacancyTable(state.vacancies.slice(0, 10), '#vacancies-preview'); renderVacancyCards(); renderApplications(); renderResumes(); renderSources(); renderVerification(); renderAgent();
}
async function loadDashboard() {
  const requests = { health: '/api/health', companies: '/api/companies', vacancies: '/api/vacancies', applications: '/api/applications', resumes: '/api/resume-profiles', sources: '/api/job-sources', verification: '/api/verification/status', observability: '/api/observability/status', agent: '/api/agent/status', notifications: '/api/notifications' };
  const entries = await Promise.all(Object.entries(requests).map(async ([key, path]) => [key, await api(path)]));
  entries.forEach(([key, value]) => { state[key] = value; });
  setApiStatus(state.health?.status === 'ok'); renderAll();
}
async function loadDashboardSafe() {
  try { await loadDashboard(); } catch (error) { setApiStatus(false, error.message); const message = `API unavailable: ${error.message}`; ['#vacancies-preview', '#vacancies-list', '#applications-list', '#resumes-list', '#sources-list', '#verification', '#agent-notifications'].forEach((selector) => { if ($(selector)) $(selector).innerHTML = empty(message); }); console.error(error); }
}
function showView(name) { $$('.view').forEach((view) => view.classList.toggle('active-view', view.id === `view-${name}`)); $$('.nav-item').forEach((button) => button.classList.toggle('active', button.dataset.view === name)); $('#page-title').textContent = name.charAt(0).toUpperCase() + name.slice(1); }

$$('.nav-item').forEach((button) => button.addEventListener('click', () => showView(button.dataset.view)));
$('#refresh').addEventListener('click', loadDashboardSafe);
$('#run-agent').addEventListener('click', async () => {
  const output = $('#agent-result');
  output.classList.remove('hidden'); output.textContent = 'Running monitoring cycle…';
  try { output.textContent = JSON.stringify(await api('/api/agent/run', { method: 'POST' }), null, 2); await loadDashboardSafe(); } catch (error) { output.textContent = error.message; }
});
$$('[data-modal]').forEach((button) => button.addEventListener('click', () => $(`#${button.dataset.modal}`).showModal()));
$$('[data-close]').forEach((button) => button.addEventListener('click', () => button.closest('dialog').close()));

$('#vacancy-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const form = new FormData(event.currentTarget); const result = $('#vacancy-result'); result.textContent = 'Creating vacancy…';
  try { const vacancy = await api('/api/vacancies', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ company_id: Number(form.get('company_id')), role_title: form.get('role_title'), description: form.get('description') || null }) }); result.textContent = `Created vacancy #${vacancy.id}`; event.currentTarget.reset(); await loadDashboardSafe(); setTimeout(() => $('#vacancy-modal').close(), 500); } catch (error) { result.textContent = error.message; }
});
$('#resume-generate-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const output = $('#resume-generate-result');
  output.classList.remove('hidden');
  output.textContent = 'Generating version…';
  try {
    const vacancyId = form.get('vacancy_id');
    const result = await api(`/api/resume-profiles/${form.get('resume_profile_id')}/generate`, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ vacancy_id: vacancyId ? Number(vacancyId) : null, provider: form.get('provider') }) });
    output.textContent = JSON.stringify({ id: result.id, version_number: result.version_number, generation_method: result.generation_method, gap_analysis: result.gap_analysis, content: result.content }, null, 2);
    await loadDashboardSafe();
  } catch (error) { output.textContent = error.message; }
});
$('#ingest-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const form = new FormData(event.currentTarget); const output = $('#ingest-result'); output.classList.remove('hidden'); output.textContent = 'Importing…';
  try { const result = await api('/api/ingest/posting', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ source_url: form.get('source_url') || null, payload: form.get('payload') }) }); output.textContent = JSON.stringify(result, null, 2); await loadDashboardSafe(); } catch (error) { output.textContent = error.message; }
});
loadDashboardSafe();
