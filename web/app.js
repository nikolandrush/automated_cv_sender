const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

const state = { health: null, companies: [], vacancies: [], postings: [], applications: [], resumes: [], sources: [], searchProfiles: [], benchmarks: null, interviews: [], calendarSettings: null, calendarStatus: null, verification: null, observability: null, agent: null, notifications: [] };
const languageLabels = {
  en: { overview: 'Overview', vacancies: 'Vacancies', applications: 'Applications', resumes: 'Resumes', sources: 'Sources', benchmarks: 'Benchmarks', interviews: 'Interviews', workspace: 'PERSONAL WORKSPACE', checking: 'Checking backend connection…', connected: 'Connected to the application API', unavailable: 'Backend unavailable', online: 'API online', offline: 'API unavailable', refresh: 'Refresh', run: 'Run cycle', running: 'Running…', cycleStarted: 'Cycle started', cycleWorking: 'Collecting sources and checking stored vacancies…', cycleDone: 'Cycle completed', cycleFailed: 'Cycle failed' },
  uk: { overview: 'Огляд', vacancies: 'Вакансії', applications: 'Відгуки', resumes: 'Резюме', sources: 'Джерела', benchmarks: 'Бенчмарки', interviews: 'Співбесіди', workspace: 'ОСОБИСТИЙ ПРОСТІР', checking: 'Перевірка зʼєднання з backend…', connected: 'Підключено до API застосунку', unavailable: 'Backend недоступний', online: 'API працює', offline: 'API недоступний', refresh: 'Оновити', run: 'Запустити цикл', running: 'Виконується…', cycleStarted: 'Цикл запущено', cycleWorking: 'Збираю джерела та перевіряю збережені вакансії…', cycleDone: 'Цикл завершено', cycleFailed: 'Помилка циклу' },
  ru: { overview: 'Обзор', vacancies: 'Вакансии', applications: 'Отклики', resumes: 'Резюме', sources: 'Источники', benchmarks: 'Бенчмарки', interviews: 'Собеседования', workspace: 'ЛИЧНОЕ ПРОСТРАНСТВО', checking: 'Проверка подключения к backend…', connected: 'Подключено к API приложения', unavailable: 'Backend недоступен', online: 'API работает', offline: 'API недоступен', refresh: 'Обновить', run: 'Запустить цикл', running: 'Выполняется…', cycleStarted: 'Цикл запущен', cycleWorking: 'Собираю источники и проверяю сохранённые вакансии…', cycleDone: 'Цикл завершён', cycleFailed: 'Ошибка цикла' },
};
let currentLanguage = localStorage.getItem('job-search-language') || 'uk';
let authenticated = false;
let authEpoch = 0;
function languageText(key) { return languageLabels[currentLanguage]?.[key] || languageLabels.uk[key]; }
function applyLanguage() {
  document.documentElement.lang = currentLanguage;
  $('#language-select').value = currentLanguage;
  $('#workspace-label').textContent = languageText('workspace');
  $('#refresh').textContent = languageText('refresh');
  if (!$('#run-agent').disabled) $('#run-agent').textContent = languageText('run');
  const labels = { overview: 'overview', vacancies: 'vacancies', applications: 'applications', resumes: 'resumes', sources: 'sources', benchmarks: 'benchmarks', interviews: 'interviews' };
  $$('.nav-item').forEach((button) => { const key = labels[button.dataset.view]; button.textContent = languageText(key); });
  const active = $('.nav-item.active')?.dataset.view || 'overview';
  $('#page-title').textContent = languageText(active);
  if (!state.health) $('#connection-note').textContent = languageText('checking');
}

async function api(path, options = {}) {
  const response = await fetch(path, { credentials: 'same-origin', cache: 'no-store', ...options });
  if (response.status === 401) {
    showAuthScreen();
    throw new Error('401: Authentication required');
  }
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
  $('#vacancies-list').innerHTML = state.vacancies.length ? state.vacancies.map((vacancy) => { const company = state.companies.find((item) => item.id === vacancy.company_id); const posting = state.postings.find((item) => item.vacancy_id === vacancy.id); const role = posting?.posting_url ? `<a class="vacancy-link" href="${escapeHtml(posting.posting_url)}" target="_blank" rel="noreferrer">${escapeHtml(vacancy.role_title)} ↗</a>` : escapeHtml(vacancy.role_title); return `<article class="card"><h3>${role}</h3><p>${escapeHtml(company?.name || `Company #${vacancy.company_id}`)}${posting?.platform ? ` · ${escapeHtml(posting.platform)}` : ''}</p><p><span class="tag">${escapeHtml(vacancy.status)}</span> · vacancy #${escapeHtml(vacancy.id)}</p><p>${escapeHtml(vacancy.location || vacancy.work_format || 'Location not specified')}</p><p class="muted">${posting?.posting_url ? 'Open original posting (відкрити оригінал)' : 'No source link (немає посилання)'}</p><button type="button" data-matching-review="${escapeHtml(vacancy.id)}">Review five-CV ranking (переглянути рейтинг CV)</button></article>`; }).join('') : empty('No vacancies yet. Create one or import a posting.');
}
function renderMatchingReview(result) {
  const rows = result.ranking || [];
  const table = rows.length ? `<table><thead><tr><th>CV</th><th>Status</th><th>Total</th><th>Semantic</th><th>Technical</th><th>Facts</th><th>Role</th><th>Evidence</th></tr></thead><tbody>${rows.map((row) => { const evidence = (row.explanation?.matched_terms || []).slice(0, 6).join(', ') || 'none'; return `<tr><td><strong>${escapeHtml(row.resume_profile_name || `CV #${row.resume_profile_id}`)}</strong></td><td><span class="tag ${row.status === 'ELIGIBLE' ? 'status-ready_for_submission' : 'status-rejected'}">${escapeHtml(row.status)}</span></td><td>${(Number(row.score) * 100).toFixed(1)}</td><td>${(Number(row.components?.semantic_similarity || 0) * 100).toFixed(1)}</td><td>${(Number(row.components?.technical_matching || 0) * 100).toFixed(1)}</td><td>${(Number(row.components?.candidate_facts_evidence || 0) * 100).toFixed(1)}</td><td>${(Number(row.components?.role_profile_compatibility || 0) * 100).toFixed(1)}</td><td>${escapeHtml(evidence)}</td></tr>`; }).join('')}</tbody></table>` : empty(result.reason || 'No ranking available.');
  $('#matching-review-output').innerHTML = `<h3>${escapeHtml(result.vacancy_title || `Vacancy #${result.vacancy_id || ''}`)}</h3><p><span class="tag ${result.status === 'MATCHED' ? 'status-submitted' : 'status-rejected'}">${escapeHtml(result.status)}</span> · top score ${result.top_score == null ? '—' : (Number(result.top_score) * 100).toFixed(1)} · margin ${result.margin == null ? '—' : (Number(result.margin) * 100).toFixed(1)}</p><p class="muted">${escapeHtml(result.reason || 'Top CV passed the confidence threshold.')} All five CVs are ranked independently; hard constraints are not compensated by semantic score.</p>${table}`;
}
function renderApplications() {
  const confirmable = new Set(['draft', 'ready_for_submission', 'needs_attention']);
  // Withdrawn applications are the auto-filtered-out false positives from
  // the role-matching scoring; showing them here is just noise, not work
  // left to do, so they are hidden from both lists entirely.
  const visible = state.applications
    .filter((application) => application.status !== 'withdrawn')
    .sort((a, b) => (b.submission_platform === 'workatastartup') - (a.submission_platform === 'workatastartup'));
  const render = (application) => { const vacancy = state.vacancies.find((item) => item.id === application.vacancy_id); const posting = state.postings.find((item) => item.id === application.posting_id); const resumeLabel = application.resume_profile_name ? `${application.resume_profile_name}${application.resume_version_number ? ` v${application.resume_version_number}` : ''}` : null; const confirmButton = confirmable.has(application.status) ? `<button type="button" data-confirm-application="${escapeHtml(application.id)}">Отметить как отправлено вручную</button>` : ''; const djinniSubmitButton = (application.submission_platform === 'djinni' && confirmable.has(application.status)) ? `<button type="button" data-submit-djinni-application="${escapeHtml(application.id)}">Отправить автоматически (Djinni)</button>` : ''; return `<article class="card application-card"><div class="card-kicker">APPLICATION #${escapeHtml(application.id)}</div><h3>${escapeHtml(vacancy?.role_title || `Vacancy #${application.vacancy_id}`)}</h3><p><span class="tag status-${escapeHtml(application.status)}">${escapeHtml(application.status)}</span> · ${escapeHtml(application.submission_platform || posting?.platform || 'Platform not specified')}</p><p>${resumeLabel ? `Резюме к отправке: <strong>${escapeHtml(resumeLabel)}</strong>` : '<span class="muted">Резюме не определено</span>'}</p><p class="muted">${posting?.posting_url ? `<a href="${escapeHtml(posting.posting_url)}" target="_blank" rel="noreferrer">Open vacancy</a>` : 'No source posting URL'}</p><p>${application.submission_reference ? `Confirmed reference: <code>${escapeHtml(application.submission_reference)}</code>` : 'No external submission confirmation yet.'}</p>${djinniSubmitButton}${confirmButton}${application.cover_letter ? `<details><summary>Cover letter (супровідний лист)</summary><p class="cover-letter">${escapeHtml(application.cover_letter)}</p></details>` : ''}<p>${escapeHtml(application.notes || 'No notes')}</p></article>`; };
  $('#applications-list').innerHTML = visible.length ? visible.map(render).join('') : empty('No applications recorded yet.');
  $('#applications-preview').innerHTML = visible.length ? visible.slice(0, 5).map((application) => { const vacancy = state.vacancies.find((item) => item.id === application.vacancy_id); return `<div class="list-item"><strong>${escapeHtml(vacancy?.role_title || `Vacancy #${application.vacancy_id}`)}</strong><small><span class="tag status-${escapeHtml(application.status)}">${escapeHtml(application.status)}</span> · ${escapeHtml(application.submission_platform || 'platform unknown')}${application.submission_reference ? ` · confirmed` : ''}</small></div>`; }).join('') : empty('No applications recorded yet.');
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
function renderBenchmark() {
  const benchmark = state.benchmarks;
  if (!benchmark || benchmark.status !== 'AVAILABLE') {
    $('#benchmark-current').textContent = 'Unavailable (недоступен)';
    $('#benchmark-summary').innerHTML = empty(benchmark?.reason || 'Benchmark report is not available.');
    $('#benchmark-table').innerHTML = empty('No benchmark results yet.');
    $('#benchmark-note').textContent = '';
    return;
  }
  $('#benchmark-current').textContent = `Current: ${benchmark.current_model} (${benchmark.current_model_version})`;
  $('#benchmark-current').className = 'status-pill ok';
  $('#benchmark-summary').innerHTML = [metric('VACANCIES', benchmark.evaluated_vacancies), metric('CV PROFILES', benchmark.evaluated_cv_count), metric('CURRENT MODEL', benchmark.current_model), metric('DIMENSIONS', benchmark.current_dimension), metric('LABELS', 'Provisional', 'human validation required')].join('');
  $('#benchmark-table').innerHTML = `<table><thead><tr><th>Model (модель)</th><th>Dimensions</th><th>Recall@1</th><th>Recall@3</th><th>MRR</th><th>Latency</th></tr></thead><tbody>${benchmark.models.map((model) => `<tr class="${model.name === benchmark.current_model ? 'benchmark-current-row' : ''}"><td><strong>${escapeHtml(model.name)}</strong>${model.name === benchmark.current_model ? '<small class="table-sub">temporary working model (тимчасова робоча модель)</small>' : ''}</td><td>${escapeHtml(model.dimensions)}</td><td>${escapeHtml(model.recall_at_1.toFixed(3))}</td><td>${escapeHtml(model.recall_at_3.toFixed(3))}</td><td>${escapeHtml(model.mrr.toFixed(3))}</td><td>${escapeHtml(model.batch_embedding_seconds.toFixed(2))} s</td></tr>`).join('')}</tbody></table>`;
  $('#benchmark-note').textContent = `${benchmark.gold_labels_status}. ${benchmark.decision_rule}`;
}
function renderCalendar() {
  const settings = state.calendarSettings || { minimum_preparation_hours: 10, same_topic_gap_minutes: 10, different_topic_gap_hours: 5 };
  const calendar = state.calendarStatus || {};
  $('#calendar-connection').innerHTML = calendar.authorized ? '<span class="tag status-submitted">Google Calendar connected (підключено)</span>' : `<span class="tag">Google Calendar not connected (не підключено)</span> <button id="connect-calendar" type="button">Connect Google Calendar (підключити)</button>`;
  $('#calendar-rules').innerHTML = `<div class="rule"><strong>${escapeHtml(settings.minimum_preparation_hours)}h</strong><span>minimum preparation (мінімальна підготовка)</span></div><div class="rule"><strong>${escapeHtml(settings.same_topic_gap_minutes)}m</strong><span>same topic gap (інтервал тієї ж теми)</span></div><div class="rule"><strong>${escapeHtml(settings.different_topic_gap_hours)}h</strong><span>different topic gap (інтервал іншого напряму)</span></div>`;
  $('#interview-application-select').innerHTML = state.applications.length ? '<option value="">Choose application (оберіть відгук)</option>' + state.applications.map((application) => { const vacancy = state.vacancies.find((item) => item.id === application.vacancy_id); return `<option value="${escapeHtml(application.id)}">#${escapeHtml(application.id)} · ${escapeHtml(vacancy?.role_title || `Vacancy #${application.vacancy_id}`)}</option>`; }).join('') : '<option value="">No applications yet (відгуків ще немає)</option>';
  $('#interviews-list').innerHTML = state.interviews.length ? state.interviews.map((item) => `<article class="card"><h3>${escapeHtml(item.title)}</h3><p><span class="tag">${escapeHtml(item.status)}</span> · ${escapeHtml(item.topic)}</p><p>${new Date(item.starts_at).toLocaleString()} — ${new Date(item.ends_at).toLocaleTimeString()}</p><p class="muted">Application #${escapeHtml(item.application_id)} · preparation ${escapeHtml(item.preparation_hours)}h</p>${item.external_event_id ? '<p><span class="tag status-submitted">Added to Google Calendar (додано)</span></p>' : (calendar.authorized ? `<button type="button" data-calendar-interview="${escapeHtml(item.id)}">Add to Google Calendar (додати)</button>` : '')}</article>`).join('') : empty('No interviews planned yet (співбесід ще не заплановано).');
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
  $('#agent-notifications').innerHTML = state.notifications.length ? state.notifications.map((item) => `<div class="list-item"><strong>${escapeHtml(item.title)}</strong><small>${escapeHtml(item.body)} · ${escapeHtml(item.status)}</small><button type="button" class="ack-notification" data-ack-notification="${item.id}">Resolved (Решено)</button></div>`).join('') : `<div class="list-item"><strong>No pending notifications</strong><small>${latest ? `Last run #${escapeHtml(latest.id)}: ${escapeHtml(latest.status)}` : 'No agent run recorded yet.'}</small></div>`;
}
function renderAll() {
  const submitted = state.applications.filter((item) => item.status === 'submitted').length;
  const reviewed = state.vacancies.length;
  $('#metrics').innerHTML = [metric('COMPANIES', state.companies.length), metric('VACANCIES REVIEWED', reviewed, 'tracked in the system'), metric('APPLICATIONS', state.applications.length), metric('CONFIRMED SENT', submitted), metric('RESUME PROFILES', state.resumes.length)].join('');
  renderVacancyTable(state.vacancies.slice(0, 10), '#vacancies-preview'); renderVacancyCards(); renderApplications(); renderReviewQueue(); renderNextSteps(); renderResumes(); renderSources(); renderBenchmark(); renderVerification(); renderAgent();
}
async function loadDashboard() {
  const requests = { health: '/api/health', companies: '/api/companies', vacancies: '/api/vacancies', postings: '/api/postings', applications: '/api/applications', resumes: '/api/resume-profiles', sources: '/api/job-sources', searchProfiles: '/api/search-profiles', benchmarks: '/api/embedding-benchmark', interviews: '/api/interviews', calendarSettings: '/api/calendar/settings', calendarStatus: '/api/calendar/status', verification: '/api/verification/status', observability: '/api/observability/status', agent: '/api/agent/status', notifications: '/api/notifications' };
  const entries = await Promise.all(Object.entries(requests).map(async ([key, path]) => [key, await api(path)]));
  entries.forEach(([key, value]) => { state[key] = value; });
  setApiStatus(state.health?.status === 'ok'); renderAll();
}
async function loadDashboardSafe() {
  try { await loadDashboard(); } catch (error) { if (`${error.message}`.startsWith('401')) return; setApiStatus(false, error.message); const message = `API unavailable: ${error.message}`; ['#vacancies-preview', '#vacancies-list', '#applications-list', '#applications-preview', '#review-preview', '#next-steps', '#resumes-list', '#sources-list', '#search-profiles-list', '#benchmark-summary', '#benchmark-table', '#interviews-list', '#calendar-rules', '#verification', '#agent-notifications'].forEach((selector) => { if ($(selector)) $(selector).innerHTML = empty(message); }); console.error(error); }
}
function showAuthScreen(message = '') {
  authenticated = false; authEpoch += 1;
  $('#auth-screen').classList.remove('hidden');
  $('#logout').classList.add('hidden');
  $('#auth-error').textContent = message;
}

function showDashboard() {
  authenticated = true; authEpoch += 1;
  $('#auth-screen').classList.add('hidden');
  $('#logout').classList.remove('hidden');
}

let agentProgressTimer = null;
let agentProgressPoll = null;
let agentProgressStartedAt = 0;

function formatSeconds(total) {
  const seconds = Math.max(0, Math.floor(total));
  return `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
}

function agentSummaryText(summary) {
  const submission = summary.submission || {};
  const lines = [
    `✅ ${languageText('cycleDone')}`,
    `Sources checked: ${summary.sources_checked ?? 0}`,
    `Postings seen: ${summary.postings_seen ?? 0}`,
    `Postings ingested: ${summary.postings_ingested ?? 0}`,
    `Applications prepared: ${summary.applications_prepared ?? 0}`,
    `Stored vacancies checked: ${summary.stored_vacancies_checked ?? 0}`,
    `Drafts promoted: ${summary.drafts_promoted ?? 0}`,
    `Notifications: ${summary.notifications_created ?? 0}`,
    `Submission: attempted ${submission.attempted ?? 0}, submitted ${submission.submitted ?? 0}, blocked ${submission.blocked ?? 0}`,
  ];
  return lines.join('\n');
}

function startAgentProgress() {
  const button = $('#run-agent');
  const progress = $('#agent-progress');
  button.disabled = true;
  button.textContent = languageText('running');
  progress.classList.remove('hidden', 'completed', 'failed');
  $('#agent-progress-title').textContent = languageText('cycleStarted');
  $('#agent-progress-detail').textContent = languageText('cycleWorking');
  $('#agent-progress-timer').textContent = '00:00';
  agentProgressStartedAt = Date.now();
  clearInterval(agentProgressTimer);
  clearInterval(agentProgressPoll);
  agentProgressTimer = setInterval(() => {
    $('#agent-progress-timer').textContent = formatSeconds((Date.now() - agentProgressStartedAt) / 1000);
  }, 500);
  agentProgressPoll = setInterval(async () => {
    try {
      const status = await api('/api/agent/status');
      const latest = status.latest_run;
      if (latest?.status === 'running') {
        $('#agent-progress-title').textContent = `${languageText('cycleStarted')} · run #${latest.id}`;
        $('#agent-progress-detail').textContent = `${languageText('cycleWorking')} (${latest.id})`;
      }
    } catch (_) { /* progress polling must not affect the running cycle */ }
  }, 2500);
}

function finishAgentProgress(ok, detail) {
  clearInterval(agentProgressTimer);
  clearInterval(agentProgressPoll);
  agentProgressTimer = null;
  agentProgressPoll = null;
  const progress = $('#agent-progress');
  const button = $('#run-agent');
  progress.classList.toggle('completed', ok);
  progress.classList.toggle('failed', !ok);
  $('#agent-progress-title').textContent = ok ? languageText('cycleDone') : languageText('cycleFailed');
  $('#agent-progress-timer').textContent = formatSeconds((Date.now() - agentProgressStartedAt) / 1000);
  if (detail) $('#agent-progress-detail').textContent = detail;
  button.disabled = false;
  button.textContent = languageText('run');
}

async function submitLogin(event) {
  event.preventDefault();
  const formElement = event.currentTarget;
  const form = new FormData(formElement);
  const error = $('#auth-error');
  error.textContent = 'Signing in…';
  try {
    const response = await fetch('/api/auth/login', {
      method: 'POST',
      credentials: 'same-origin',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: form.get('username'), password: form.get('password') }),
    });
    if (!response.ok) {
      let detail = await response.text();
      try { detail = JSON.parse(detail).detail || detail; } catch (_) { /* plain text */ }
      error.textContent = detail || 'Sign in failed';
      return;
    }
    formElement.reset();
    showDashboard();
    await loadDashboardSafe();
  } catch (failure) {
    error.textContent = `Sign in failed: ${failure.message}`;
  }
}

async function initAuth() {
  try {
    const response = await fetch('/api/auth/me', { credentials: 'same-origin', cache: 'no-store' });
    if (!response.ok) { showAuthScreen(response.status === 503 ? 'Authentication is not configured on the server.' : ''); return; }
    showDashboard();
    await loadDashboardSafe();
  } catch (_) {
    showAuthScreen('Backend is unreachable.');
  }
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
  if ($('#run-agent').disabled) return;
  const output = $('#agent-result');
  output.classList.remove('hidden');
  output.textContent = '⏳ ' + languageText('cycleWorking');
  startAgentProgress();
  try {
    const summary = await api('/api/agent/run', { method: 'POST' });
    finishAgentProgress(true, agentSummaryText(summary));
    output.textContent = agentSummaryText(summary);
    await loadDashboardSafe();
  } catch (error) {
    finishAgentProgress(false, error.message);
    output.textContent = `❌ ${languageText('cycleFailed')}: ${error.message}`;
  }
});
$$('[data-modal]').forEach((button) => button.addEventListener('click', () => $(`#${button.dataset.modal}`).showModal()));
$$('[data-close]').forEach((button) => button.addEventListener('click', () => button.closest('dialog').close()));

$('#vacancy-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const formElement = event.currentTarget; const form = new FormData(formElement); const result = $('#vacancy-result'); result.textContent = 'Creating vacancy…';
  try { const vacancy = await api('/api/vacancies', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ company_id: Number(form.get('company_id')), role_title: form.get('role_title'), description: form.get('description') || null }) }); result.textContent = `Created vacancy #${vacancy.id}`; formElement.reset(); await loadDashboardSafe(); setTimeout(() => $('#vacancy-modal').close(), 500); } catch (error) { result.textContent = error.message; }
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
  event.preventDefault(); const formElement = event.currentTarget; const form = new FormData(formElement); const output = $('#interview-result'); output.classList.remove('hidden'); output.textContent = 'Checking calendar rules…';
  try { const result = await api('/api/interviews', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ application_id: Number(form.get('application_id')), title: form.get('title'), topic: form.get('topic'), starts_at: new Date(form.get('starts_at')).toISOString(), ends_at: new Date(form.get('ends_at')).toISOString() }) }); output.textContent = JSON.stringify(result, null, 2); formElement.reset(); await loadDashboardSafe(); } catch (error) { output.textContent = error.message; }
});
document.addEventListener('click', async (event) => {
  const ack = event.target.closest('[data-ack-notification]');
  if (ack) {
    ack.disabled = true;
    try { await api(`/api/notifications/${ack.dataset.ackNotification}/acknowledge`, { method: 'POST' }); await loadDashboardSafe(); } catch (error) { ack.disabled = false; alert(error.message); }
    return;
  }
  const confirmApplication = event.target.closest('[data-confirm-application]');
  if (confirmApplication) {
    const reference = prompt('Как подтвердить отправку? Укажите ссылку/номер заявки или просто "отправлено вручную".', 'отправлено вручную');
    if (reference === null || !reference.trim()) return;
    confirmApplication.disabled = true;
    try {
      await api(`/api/applications/${confirmApplication.dataset.confirmApplication}/confirm-submission?${new URLSearchParams({ submission_reference: reference.trim() })}`, { method: 'POST' });
      await loadDashboardSafe();
    } catch (error) { confirmApplication.disabled = false; alert(error.message); }
    return;
  }
  const submitDjinni = event.target.closest('[data-submit-djinni-application]');
  if (submitDjinni) {
    if (!confirm('Отправить эту заявку на Djinni автоматически прямо сейчас?')) return;
    submitDjinni.disabled = true;
    submitDjinni.textContent = 'Отправляю…';
    try {
      const result = await api(`/api/applications/${submitDjinni.dataset.submitDjinniApplication}/submit/djinni`, { method: 'POST' });
      await loadDashboardSafe();
      alert(`Результат: ${result.outcome} (статус заявки: ${result.status})\n\n${result.detail || 'Без дополнительных деталей.'}`);
    } catch (error) { submitDjinni.disabled = false; submitDjinni.textContent = 'Отправить автоматически (Djinni)'; alert(error.message); }
    return;
  }
  const review = event.target.closest('[data-matching-review]');
  if (review) { const output = $('#matching-review-output'); output.innerHTML = 'Calculating review…'; try { renderMatchingReview(await api(`/api/vacancies/${review.dataset.matchingReview}/matching-review`)); } catch (error) { output.textContent = error.message; } return; }
  const connect = event.target.closest('#connect-calendar');
  if (connect) { window.location.href = '/api/calendar/oauth/start'; return; }
  const button = event.target.closest('[data-calendar-interview]');
  if (!button) return;
  button.disabled = true;
  try { await api(`/api/interviews/${button.dataset.calendarInterview}/calendar`, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ user_confirmed: true }) }); await loadDashboardSafe(); } catch (error) { button.disabled = false; alert(error.message); }
});
$('#auth-form').addEventListener('submit', submitLogin);
$('#logout').addEventListener('click', async () => {
  try { await fetch('/api/auth/logout', { method: 'POST', credentials: 'same-origin' }); } catch (_) { /* cookie may already be gone */ }
  showAuthScreen();
});
applyLanguage();
initAuth();
