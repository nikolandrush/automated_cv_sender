const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

const state = { health: null, companies: [], vacancies: [], postings: [], applications: [], resumes: [], sources: [], searchProfiles: [], interviews: [], calendarSettings: null, verification: null, observability: null, agent: null, notifications: [] };
const languageLabels = {
  en: { overview: 'Overview', vacancies: 'Vacancies', applications: 'Applications', resumes: 'Resumes', sources: 'Sources', interviews: 'Interviews', workspace: 'PERSONAL WORKSPACE', checking: 'Checking backend connection…', connected: 'Connected to the application API', unavailable: 'Backend unavailable', online: 'API online', offline: 'API unavailable', refresh: 'Refresh', run: 'Run cycle' },
  uk: { overview: 'Огляд', vacancies: 'Вакансії', applications: 'Відгуки', resumes: 'Резюме', sources: 'Джерела', interviews: 'Співбесіди', workspace: 'ОСОБИСТИЙ ПРОСТІР', checking: 'Перевірка зʼєднання з backend…', connected: 'Підключено до API застосунку', unavailable: 'Backend недоступний', online: 'API працює', offline: 'API недоступний', refresh: 'Оновити', run: 'Запустити цикл' },
  ru: { overview: 'Обзор', vacancies: 'Вакансии', applications: 'Отклики', resumes: 'Резюме', sources: 'Источники', interviews: 'Собеседования', workspace: 'ЛИЧНОЕ ПРОСТРАНСТВО', checking: 'Проверка подключения к backend…', connected: 'Подключено к API приложения', unavailable: 'Backend недоступен', online: 'API работает', offline: 'API недоступен', refresh: 'Обновить', run: 'Запустить цикл' },
};
let currentLanguage = localStorage.getItem('job-search-language') || 'uk';
function languageText(key) { return languageLabels[currentLanguage]?.[key] || languageLabels.uk[key]; }
function applyLanguage() {
  document.documentElement.lang = currentLanguage;
  $('#language-select').value = currentLanguage;
  $('#workspace-label').textContent = languageText('workspace');
  $('#refresh').textContent = languageText('refresh');
  $('#run-agent').textContent = languageText('run');
  const labels = { overview: 'overview', vacancies: 'vacancies', applications: 'applications', resumes: 'resumes', sources: 'sources', interviews: 'interviews' };
  $$('.nav-item').forEach((button) => { const key = labels[button.dataset.view]; button.textContent = languageText(key); });
  const active = $('.nav-item.active')?.dataset.view || 'overview';
  $('#page-title').textContent = languageText(active);
  if (!state.health) $('#connection-note').textContent = languageText('checking');
}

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
  element.textContent = online ? languageText('online') : languageText('offline');
  element.className = `status-pill ${online ? 'ok' : 'blocked'}`;
  if (detail) element.title = detail;
  $('#connection-note').textContent = online ? languageText('connected') : `${languageText('unavailable')}${detail ? ` · ${detail}` : ''}`;
}

function renderVacancyTable(items, target) {
  $(target).innerHTML = items.length ? `<table><thead><tr><th>Role</th><th>Company</th><th>Sources</th><th>Review</th><th>Application</th></tr></thead><tbody>${items.map((vacancy) => { const company = state.companies.find((item) => item.id === vacancy.company_id); const postings = state.postings.filter((item) => item.vacancy_id === vacancy.id); const application = state.applications.find((item) => item.vacancy_id === vacancy.id); return `<tr><td><strong>${escapeHtml(vacancy.role_title)}</strong><small class="table-sub">#${escapeHtml(vacancy.id)}</small></td><td>${escapeHtml(company?.name || `Company #${vacancy.company_id}`)}</td><td>${postings.length ? postings.map((item) => `<span class="tag tag-source">${escapeHtml(item.platform)}</span>`).join(' ') : '—'}</td><td><span class="tag">${escapeHtml(postings.some((item) => item.status === 'pending_review') ? 'pending review' : 'tracked')}</span></td><td>${application ? `<span class="tag status-${escapeHtml(application.status)}">${escapeHtml(application.status)}</span>` : 'Not prepared'}</td></tr>`; }).join('')}</tbody></table>` : empty('No vacancies yet.');
}
function renderVacancyCards() {
  $('#vacancies-list').innerHTML = state.vacancies.length ? state.vacancies.map((vacancy) => { const company = state.companies.find((item) => item.id === vacancy.company_id); const posting = state.postings.find((item) => item.vacancy_id === vacancy.id); const role = posting?.posting_url ? `<a class="vacancy-link" href="${escapeHtml(posting.posting_url)}" target="_blank" rel="noreferrer">${escapeHtml(vacancy.role_title)} ↗</a>` : escapeHtml(vacancy.role_title); return `<article class="card"><h3>${role}</h3><p>${escapeHtml(company?.name || `Company #${vacancy.company_id}`)}${posting?.platform ? ` · ${escapeHtml(posting.platform)}` : ''}</p><p><span class="tag">${escapeHtml(vacancy.status)}</span> · vacancy #${escapeHtml(vacancy.id)}</p><p>${escapeHtml(vacancy.location || vacancy.work_format || 'Location not specified')}</p><p class="muted">${posting?.posting_url ? 'Open original posting (відкрити оригінал)' : 'No source link (немає посилання)'}</p></article>`; }).join('') : empty('No vacancies yet. Create one or import a posting.');
}
function renderApplications() {
  const render = (application) => { const vacancy = state.vacancies.find((item) => item.id === application.vacancy_id); const posting = state.postings.find((item) => item.id === application.posting_id); return `<article class="card application-card"><div class="card-kicker">APPLICATION #${escapeHtml(application.id)}</div><h3>${escapeHtml(vacancy?.role_title || `Vacancy #${application.vacancy_id}`)}</h3><p><span class="tag status-${escapeHtml(application.status)}">${escapeHtml(application.status)}</span> · ${escapeHtml(application.submission_platform || posting?.platform || 'Platform not specified')}</p><p class="muted">${posting?.posting_url ? `<a href="${escapeHtml(posting.posting_url)}" target="_blank" rel="noreferrer">Open vacancy</a>` : 'No source posting URL'}</p><p>${application.submission_reference ? `Confirmed reference: <code>${escapeHtml(application.submission_reference)}</code>` : 'No external submission confirmation yet.'}</p><p>${escapeHtml(application.notes || 'No notes')}</p></article>`; };
  $('#applications-list').innerHTML = state.applications.length ? state.applications.map(render).join('') : empty('No applications recorded yet.');
  $('#applications-preview').innerHTML = state.applications.length ? state.applications.slice(0, 5).map((application) => { const vacancy = state.vacancies.find((item) => item.id === application.vacancy_id); return `<div class="list-item"><strong>${escapeHtml(vacancy?.role_title || `Vacancy #${application.vacancy_id}`)}</strong><small><span class="tag status-${escapeHtml(application.status)}">${escapeHtml(application.status)}</span> · ${escapeHtml(application.submission_platform || 'platform unknown')}${application.submission_reference ? ` · confirmed` : ''}</small></div>`; }).join('') : empty('No applications recorded yet.');
}
function renderReviewQueue() {
  $('#review-preview').innerHTML = state.vacancies.length ? state.vacancies.slice(0, 8).map((vacancy) => { const postings = state.postings.filter((item) => item.vacancy_id === vacancy.id); const application = state.applications.find((item) => item.vacancy_id === vacancy.id); const company = state.companies.find((item) => item.id === vacancy.company_id); return `<div class="list-item"><strong>${escapeHtml(vacancy.role_title)}</strong><small>${escapeHtml(company?.name || `Company #${vacancy.company_id}`)} · ${postings.length} source${postings.length === 1 ? '' : 's'} · ${application ? `application ${escapeHtml(application.status)}` : 'not applied'}</small></div>`; }).join('') : empty('No considered vacancies yet.');
}
function renderNextSteps() {
  const prepared = state.applications.filter((item) => item.status === 'ready_for_submission').length;
  const submitted = state.applications.filter((item) => item.status === 'submitted').length;
  $('#next-steps').innerHTML = `<div class="status-flow"><div class="flow-step done"><strong>1. Discovery (пошук)</strong><span>${state.postings.length} Djinni postings saved (збережено публікацій)</span></div><div class="flow-step done"><strong>2. Review (розгляд)</strong><span>${state.vacancies.length} vacancies scored (вакансій оцінено)</span></div><div class="flow-step current"><strong>3. Prepared applications (підготовлені відгуки)</strong><span>${prepared} ready, ${submitted} confirmed sent (готові, підтверджено відправку)</span></div><div class="flow-step next"><strong>4. Next (далі)</strong><span>Review the two prepared applications, then connect an authenticated Djinni session and confirm one real submission (перевірити 2 підготовлені заявки, підключити авторизовану сесію Djinni та підтвердити один реальний відгук).</span></div></div>`;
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
  $('#search-profiles-list').innerHTML = state.searchProfiles.length ? state.searchProfiles.map((profile) => `<article class="card filter-card" data-profile-id="${escapeHtml(profile.id)}"><h3>${escapeHtml(profile.name)}</h3><label>Min score (мінімальний score)<input class="profile-min-score" type="number" min="0" max="100" value="${escapeHtml(profile.min_score)}" /></label><label>Include keywords (шукати, через кому)<textarea class="profile-include" rows="2">${escapeHtml((profile.include_keywords || []).join(', '))}</textarea></label><label>Exclude keywords (виключити, через кому)<textarea class="profile-exclude" rows="2">${escapeHtml((profile.exclude_keywords || []).join(', '))}</textarea></label><label class="checkbox-label"><input class="profile-enabled" type="checkbox" ${profile.enabled ? 'checked' : ''} /> Enabled (увімкнено)</label><button class="save-profile" type="button">Save filters (Зберегти фільтри)</button><p class="profile-save-result muted"></p></article>`).join('') : empty('No search profiles configured.');
}
function renderCalendar() {
  const settings = state.calendarSettings || { minimum_preparation_hours: 10, same_topic_gap_minutes: 10, different_topic_gap_hours: 5 };
  $('#calendar-rules').innerHTML = `<div class="rule"><strong>${escapeHtml(settings.minimum_preparation_hours)}h</strong><span>minimum preparation (мінімальна підготовка)</span></div><div class="rule"><strong>${escapeHtml(settings.same_topic_gap_minutes)}m</strong><span>same topic gap (інтервал тієї ж теми)</span></div><div class="rule"><strong>${escapeHtml(settings.different_topic_gap_hours)}h</strong><span>different topic gap (інтервал іншого напряму)</span></div>`;
  $('#interview-application-select').innerHTML = state.applications.length ? '<option value="">Choose application (оберіть відгук)</option>' + state.applications.map((application) => { const vacancy = state.vacancies.find((item) => item.id === application.vacancy_id); return `<option value="${escapeHtml(application.id)}">#${escapeHtml(application.id)} · ${escapeHtml(vacancy?.role_title || `Vacancy #${application.vacancy_id}`)}</option>`; }).join('') : '<option value="">No applications yet (відгуків ще немає)</option>';
  $('#interviews-list').innerHTML = state.interviews.length ? state.interviews.map((item) => `<article class="card"><h3>${escapeHtml(item.title)}</h3><p><span class="tag">${escapeHtml(item.status)}</span> · ${escapeHtml(item.topic)}</p><p>${new Date(item.starts_at).toLocaleString()} — ${new Date(item.ends_at).toLocaleTimeString()}</p><p class="muted">Application #${escapeHtml(item.application_id)} · preparation ${escapeHtml(item.preparation_hours)}h</p></article>`).join('') : empty('No interviews planned yet (співбесід ще не заплановано).');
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
  const submitted = state.applications.filter((item) => item.status === 'submitted').length;
  const reviewed = state.vacancies.length;
  $('#metrics').innerHTML = [metric('COMPANIES', state.companies.length), metric('VACANCIES REVIEWED', reviewed, 'tracked in the system'), metric('APPLICATIONS', state.applications.length), metric('CONFIRMED SENT', submitted), metric('RESUME PROFILES', state.resumes.length)].join('');
  renderVacancyTable(state.vacancies.slice(0, 10), '#vacancies-preview'); renderVacancyCards(); renderApplications(); renderReviewQueue(); renderNextSteps(); renderResumes(); renderSources(); renderVerification(); renderAgent();
}
async function loadDashboard() {
  const requests = { health: '/api/health', companies: '/api/companies', vacancies: '/api/vacancies', postings: '/api/postings', applications: '/api/applications', resumes: '/api/resume-profiles', sources: '/api/job-sources', searchProfiles: '/api/search-profiles', interviews: '/api/interviews', calendarSettings: '/api/calendar/settings', verification: '/api/verification/status', observability: '/api/observability/status', agent: '/api/agent/status', notifications: '/api/notifications' };
  const entries = await Promise.all(Object.entries(requests).map(async ([key, path]) => [key, await api(path)]));
  entries.forEach(([key, value]) => { state[key] = value; });
  setApiStatus(state.health?.status === 'ok'); renderAll();
}
async function loadDashboardSafe() {
  try { await loadDashboard(); } catch (error) { setApiStatus(false, error.message); const message = `API unavailable: ${error.message}`; ['#vacancies-preview', '#vacancies-list', '#applications-list', '#applications-preview', '#review-preview', '#next-steps', '#resumes-list', '#sources-list', '#search-profiles-list', '#interviews-list', '#calendar-rules', '#verification', '#agent-notifications'].forEach((selector) => { if ($(selector)) $(selector).innerHTML = empty(message); }); console.error(error); }
}
function showView(name) { $$('.view').forEach((view) => view.classList.toggle('active-view', view.id === `view-${name}`)); $$('.nav-item').forEach((button) => button.classList.toggle('active', button.dataset.view === name)); $('#page-title').textContent = languageText(name); }

$$('.nav-item').forEach((button) => button.addEventListener('click', () => showView(button.dataset.view)));
$('#language-select').addEventListener('change', (event) => { currentLanguage = event.target.value; localStorage.setItem('job-search-language', currentLanguage); applyLanguage(); setApiStatus(state.health?.status === 'ok'); });
$('#search-profiles-list').addEventListener('click', async (event) => {
  const button = event.target.closest('.save-profile');
  if (!button) return;
  const card = button.closest('.filter-card');
  const result = card.querySelector('.profile-save-result');
  const csv = (selector) => card.querySelector(selector).value.split(',').map((item) => item.trim()).filter(Boolean);
  result.textContent = 'Saving…';
  try {
    const current = state.searchProfiles.find((item) => String(item.id) === card.dataset.profileId);
    await api(`/api/search-profiles/${card.dataset.profileId}`, { method: 'PATCH', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({...current, name: current.name, include_keywords: csv('.profile-include'), exclude_keywords: csv('.profile-exclude'), min_score: Number(card.querySelector('.profile-min-score').value), enabled: card.querySelector('.profile-enabled').checked}) });
    result.textContent = 'Saved (збережено)'; await loadDashboardSafe();
  } catch (error) { result.textContent = error.message; }
});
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
$('#interview-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const form = new FormData(event.currentTarget); const output = $('#interview-result'); output.classList.remove('hidden'); output.textContent = 'Checking calendar rules…';
  try { const result = await api('/api/interviews', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ application_id: Number(form.get('application_id')), title: form.get('title'), topic: form.get('topic'), starts_at: new Date(form.get('starts_at')).toISOString(), ends_at: new Date(form.get('ends_at')).toISOString() }) }); output.textContent = JSON.stringify(result, null, 2); event.currentTarget.reset(); await loadDashboardSafe(); } catch (error) { output.textContent = error.message; }
});
applyLanguage();
loadDashboardSafe();
