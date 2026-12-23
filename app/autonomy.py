"""Safe autonomous-cycle primitives.

The orchestrator persists every run and creates user notifications for work that
cannot be completed safely. It never treats a click, a prepared application, or
an unavailable adapter as a successful submission.
"""
from dataclasses import dataclass, replace as dataclasses_replace
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.cover_letter import build_cover_letter
from app.db import engine
from app.grey_zone import backfill_application_confidence, send_grey_zone_backfill_digest
from app.ingestion import PLACEHOLDER_COMPANIES, PostingIdentityConflict, ingest_posting
from app.normalization import normalize_text as _normalize_company_text
from app.models import AgentRun, Application, ApplicationStatus, ApplicationStatusHistory, CandidateFact, JobSource, Notification, ResumeProfile, ResumeVersion, RoleProfile, SearchProfile, Vacancy
from app.resume_generator import AdaptedResumeProvider
from app.scoring import is_junior_only_title, matches_search_profile, score_vacancy
from app.semantic_matching import match_vacancy
from app.sources.djinni_details import fetch_job_details
from app.sources.djinni_search import collect_postings
from app.sources.dou import DOUAdapter
from app.sources.djinni import DjinniAdapter
from app.telegram import build_grey_zone_message, build_ineligible_review_message, build_review_needed_message, build_vacancy_message, send_telegram_message, send_telegram_message_with_button


AUTONOMOUS_LOCK_KEY = 73194201


def _top_match_confidence(matching: dict[str, object]) -> float:
    ranking = matching.get("ranking") or []
    eligible = [item for item in ranking if isinstance(item, dict) and item.get("status") == "ELIGIBLE"]
    pool = eligible or [item for item in ranking if isinstance(item, dict)]
    return max((float(item.get("score", 0.0)) for item in pool), default=0.0)


@dataclass(frozen=True)
class ActionDecision:
    action: str
    allowed: bool
    reason: str


class ActionPolicy:
    """Decide whether an external action is safe and supported."""

    def __init__(self, auto_submit: bool | None = None) -> None:
        self.auto_submit = settings.autonomous_auto_submit if auto_submit is None else auto_submit

    def submit_application(self, application: Application, *, submit_adapter_available: bool) -> ActionDecision:
        if not self.auto_submit:
            return ActionDecision("submit_application", False, "Automatic submission is disabled by policy")
        if application.status not in {ApplicationStatus.DRAFT, ApplicationStatus.READY_FOR_SUBMISSION}:
            return ActionDecision("submit_application", False, "Application is not in draft state; duplicate submission is forbidden")
        if not application.submission_url:
            return ActionDecision("submit_application", False, "No verified submission channel is available")
        if not submit_adapter_available:
            return ActionDecision("submit_application", False, "No real submission adapter is connected")
        return ActionDecision("submit_application", True, "Application has a verified channel and can be submitted")


class AgentOrchestrator:
    """Run one persisted monitoring cycle without pretending unsupported work succeeded."""

    def __init__(self, db: Session, policy: ActionPolicy | None = None) -> None:
        self.db = db
        self.policy = policy or ActionPolicy()
        self._pending_notifications: set[str] = set()

    def _notify_once(self, kind: str, title: str, body: str) -> Notification | None:
        """Create the Notification row once per dedupe key and return it (or None if it already existed).

        Flushed immediately so callers get a real ``id`` to put in a Telegram
        button's ``callback_data`` before the row is committed.
        """
        dedupe_key = f"{kind}:{title}"
        if dedupe_key in self._pending_notifications:
            return None
        existing = self.db.scalar(select(Notification).where(Notification.dedupe_key == dedupe_key))
        self._pending_notifications.add(dedupe_key)
        if existing is None:
            notification = Notification(kind=kind, dedupe_key=dedupe_key, title=title, body=body)
            self.db.add(notification)
            self.db.flush()
            return notification
        return None

    def _resolve_placeholder_company(self, parsed):
        """Replace a missing/"Unknown company" RSS company name with the real one.

        Djinni's RSS feed omits the employer for many items, which used to
        create a second ``Vacancy`` under the placeholder company even when
        the same role already exists (correctly identified) from another
        source — ``ingest_posting`` dedupes on (company, normalized title),
        and two different companies never collide. The public job page's own
        JSON-LD almost always has the real name, so this reads that before
        the posting is deduped, instead of after a duplicate already exists.
        """
        if (parsed.platform or "").casefold() != "djinni":
            return parsed
        if _normalize_company_text(parsed.company_name) not in PLACEHOLDER_COMPANIES:
            return parsed
        url = parsed.application_url or parsed.posting_url
        if not url:
            return parsed
        try:
            details = fetch_job_details(url)
        except Exception:  # noqa: BLE001 - this is a best-effort lookup, never fatal
            return parsed
        company_name = (details.company_name or "").strip()
        if not company_name or _normalize_company_text(company_name) in PLACEHOLDER_COMPANIES:
            return parsed
        return dataclasses_replace(parsed, company_name=company_name)

    def _enrich_vacancy(self, posting, vacancy, *, notify: bool = True) -> bool:
        """Fill missing structured location/work format from the public job page."""
        if vacancy.location and vacancy.work_format:
            return False
        if (posting.platform or "").casefold() != "djinni":
            return False
        url = posting.application_url or posting.posting_url
        if not url:
            return False
        try:
            details = fetch_job_details(url)
        except Exception as exc:  # noqa: BLE001 - enrichment must not stop the cycle
            if notify:
                self._notify_once("vacancy_details_failed", f"Vacancy details unavailable: {vacancy.role_title}", f"Could not read public Djinni job details: {exc}")
            return False
        changed = False
        if not vacancy.location and details.location:
            vacancy.location = details.location
            changed = True
        if not vacancy.work_format and details.work_format:
            vacancy.work_format = details.work_format
            changed = True
        if changed:
            self.db.commit()
        return changed

    def _prepare_application(self, posting, vacancy, *, notify: bool = True) -> str:
        """Run one vacancy through scoring, CV matching and application preparation.

        Returns a short outcome label so a full rebuild can report every stage
        instead of silently skipping most of the imported vacancies.
        """
        if vacancy is None or posting is None:
            return "no_posting"
        # Only one application per *posting* is blocked here. The same vacancy
        # cross-posted on several platforms (e.g. Djinni and Work at a
        # Startup) is now applied to on each one separately, to raise the
        # odds the candidate gets noticed; a second posting on the same
        # platform (a repost) still counts as already applied.
        existing = self.db.scalar(
            select(Application).where(
                or_(
                    Application.posting_id == posting.id,
                    and_(Application.vacancy_id == vacancy.id, Application.submission_platform == posting.platform.casefold()),
                )
            )
        )
        if existing is not None:
            return "already_applied"
        profiles = list(self.db.scalars(select(ResumeProfile).where(ResumeProfile.status != "archived").order_by(ResumeProfile.id)))
        roles = list(self.db.scalars(select(RoleProfile).where(RoleProfile.enabled.is_(True))))
        search_profiles = list(self.db.scalars(select(SearchProfile).where(SearchProfile.enabled.is_(True))))
        facts = list(self.db.scalars(select(CandidateFact).where(CandidateFact.confirmed.is_(True))))
        score = score_vacancy(vacancy, roles, profiles, facts)
        # Missing required evidence always blocks auto-submission, but when the
        # vacancy still matched a RoleProfile and scored close enough to be a
        # real candidate, it is worth a manual-review draft rather than
        # vanishing with only a notification — the auto_submit gate further
        # down still keeps it from ever being sent without a human decision.
        close_miss = not score.eligible and bool(score.matched_profiles) and score.score >= settings.telegram_manual_review_min_score
        # Kept so that, if this turns into a close-miss draft below, the
        # earlier "not eligible" notification can be reconciled instead of
        # sitting in the pending list forever looking contradictory next to
        # a real Application for the same vacancy.
        ineligible_notification = None
        if not score.eligible:
            platform = next((item.platform for item in vacancy.postings if item.platform), "source")
            ineligible_notification = self.db.scalar(select(Notification).where(Notification.dedupe_key == f"vacancy_not_eligible:{platform} vacancy not eligible: {vacancy.role_title}"))
            if notify:
                url = posting.application_url or posting.posting_url
                body = f"Score {score.score}/100. {score.rationale}. Missing required terms: {', '.join(score.missing_required_terms) or 'none'}."
                if url:
                    body += f" {url}"
                notification = self._notify_once("vacancy_not_eligible", f"{platform} vacancy not eligible: {vacancy.role_title}", body)
                if notification is not None:
                    ineligible_notification = notification
                if notification is not None and close_miss:
                    message_id = send_telegram_message_with_button(
                        build_ineligible_review_message(
                            title=vacancy.role_title,
                            company=getattr(getattr(vacancy, "company", None), "name", None),
                            location=vacancy.location,
                            work_format=vacancy.work_format,
                            score=score.score,
                            missing_terms=score.missing_required_terms,
                            url=posting.application_url or posting.posting_url,
                            platform=platform,
                        ),
                        notification_id=notification.id,
                    )
                    notification.telegram_message_id = message_id
            if not close_miss:
                return "not_eligible"
        # Structured details are only fetched for vacancies that already pass the
        # evidence-based prefilter, which keeps public-page requests bounded.
        self._enrich_vacancy(posting, vacancy, notify=notify)
        matching_search = [item for item in search_profiles if matches_search_profile(vacancy, item) and score.score >= item.min_score]
        if search_profiles and not matching_search:
            return "no_search_profile"
        matching = match_vacancy(self.db, vacancy)
        review_required = matching.get("status") != "MATCHED"
        if review_required:
            eligible_ranking = [item for item in matching.get("ranking", []) if item.get("status") == "ELIGIBLE"]
            if not eligible_ranking and close_miss:
                # semantic_matching.py applies the very same required-terms gate
                # (BLOCKED_HARD_CONSTRAINT) that made this a close_miss at the
                # score_vacancy stage, so every CV is blocked here too, for the
                # identical reason. Falling back to the best-ranked CV anyway
                # keeps this vacancy from silently dying a second time right
                # after the score-level gate already decided it deserves a
                # manual-review draft.
                all_ranking = [item for item in matching.get("ranking", []) if isinstance(item, dict) and "score" in item]
                if all_ranking:
                    all_ranking.sort(key=lambda item: item["score"], reverse=True)
                    eligible_ranking = all_ranking[:1]
            if not eligible_ranking:
                # Deliberately silent (Notification row only, no Telegram send): this
                # branch fires for every vacancy that merely matched a role keyword
                # but has no usable CV at all, which in practice includes a lot of
                # titles that are not actually relevant (e.g. "Quality Engineering
                # Manager"); alerting on all of them turned into noise. See the
                # 2026-12-16 incident where this was briefly wired to Telegram.
                if notify:
                    reason = str(matching.get("reason") or "Semantic matching requires user review; no application was created.")
                    self._notify_once("resume_selection_required", f"CV selection required: {vacancy.role_title}", reason)
                return "semantic_review"
            # An eligible vacancy with an uncertain CV choice is still worth a
            # review draft. Draft applications are never auto-submitted.
            eligible_ranking.sort(key=lambda item: item["score"], reverse=True)
            selected_id = eligible_ranking[0]["resume_profile_id"]
        else:
            selected_id = matching.get("selected_resume_profile_id")
        profile = next((item for item in profiles if item.id == selected_id), None)
        if profile is None:
            if notify:
                reason = "Semantic matching did not return a valid selected CV; no application was created."
                notification = self._notify_once("resume_selection_required", f"CV selection required: {vacancy.role_title}", reason)
                if notification is not None:
                    platform_label = next((item.platform for item in vacancy.postings if item.platform), "source")
                    message_id = send_telegram_message_with_button(
                        build_review_needed_message(
                            title=vacancy.role_title,
                            company=getattr(getattr(vacancy, "company", None), "name", None),
                            location=vacancy.location,
                            work_format=vacancy.work_format,
                            reason=reason,
                            url=posting.application_url or posting.posting_url,
                            platform=platform_label,
                        ),
                        notification_id=notification.id,
                    )
                    notification.telegram_message_id = message_id
            return "no_resume"
        result = AdaptedResumeProvider().generate(profile, vacancy, facts)
        latest = self.db.scalar(select(func.max(ResumeVersion.version_number)).where(ResumeVersion.resume_profile_id == profile.id)) or 0
        version = ResumeVersion(resume_profile_id=profile.id, vacancy_id=vacancy.id, version_number=latest + 1, content=result.content, generation_method=result.generation_method, gap_analysis=result.gap_analysis, used_fact_ids=result.used_fact_ids)
        self.db.add(version)
        self.db.flush()
        platform = posting.platform.casefold()
        letter = build_cover_letter(vacancy, profile, facts)
        auto_submit_threshold = settings.autonomous_auto_submit_min_score
        confidence_threshold = settings.autonomous_auto_submit_min_confidence
        match_confidence = _top_match_confidence(matching)
        junior_only = is_junior_only_title(vacancy.role_title)
        auto_submit = (
            score.eligible
            and not review_required
            and score.score >= auto_submit_threshold
            and match_confidence > confidence_threshold
            and not junior_only
        )
        status = "ready_for_submission" if auto_submit else "draft"
        if not score.eligible:
            review_reason = f"не хватает подтверждённого опыта: {', '.join(score.missing_required_terms)}"
        elif junior_only:
            review_reason = "Junior-вакансия — автоотправка отключена, требуется подтверждение вручную"
        elif review_required:
            review_reason = "неуверенный выбор CV (semantic review)"
        elif score.score < auto_submit_threshold:
            review_reason = f"score {score.score} ниже порога автоотправки {auto_submit_threshold}"
        elif match_confidence <= confidence_threshold:
            review_reason = f"confidence {match_confidence:.3f} не выше порога автоотправки {confidence_threshold:.2f}"
        else:
            review_reason = ""
        application = Application(vacancy_id=vacancy.id, posting_id=posting.id, submission_platform=platform, submission_url=posting.application_url, status=status, cover_letter=letter, resume_version_id=version.id, notes=f"Prepared automatically; score={score.score}; match_confidence={match_confidence:.3f}; resume_version_id={version.id}; semantic_review={review_required}; auto_submit={auto_submit}; auto_submit_threshold={auto_submit_threshold}; auto_submit_min_confidence={confidence_threshold:.2f}; submission requires authenticated {platform} flow.")
        self.db.add(application)
        self.db.flush()
        if ineligible_notification is not None and ineligible_notification.status == "pending":
            # A draft Application now exists for this vacancy after all (the
            # close_miss path above), so the earlier "not eligible" alert is
            # stale — acknowledge it instead of leaving it next to a real
            # Application in the pending list, which read as a bug.
            ineligible_notification.status = "acknowledged"
            ineligible_notification.acknowledged_at = datetime.now(timezone.utc).replace(tzinfo=None)
            ineligible_notification.application_id = application.id
        self.db.commit()
        grey_zone_sent = False
        if settings.telegram_grey_zone_min <= match_confidence <= settings.telegram_grey_zone_max:
            grey_notification = None
            if notify:
                grey_notification = self._notify_once(
                    "grey_zone_vacancy",
                    f"Grey zone vacancy: {vacancy.role_title}",
                    f"Application #{application.id} created with matching confidence {match_confidence:.3f}. {review_reason}",
                )
            grey_message = build_grey_zone_message(
                application_id=application.id,
                title=vacancy.role_title,
                company=getattr(getattr(vacancy, "company", None), "name", None),
                location=vacancy.location,
                work_format=vacancy.work_format,
                score=score.score,
                confidence=match_confidence,
                threshold=auto_submit_threshold,
                resume_profile=profile.name,
                status=status,
                reason=review_reason,
                url=posting.application_url or posting.posting_url,
                platform=platform,
            )
            if grey_notification is not None:
                message_id = send_telegram_message_with_button(grey_message, notification_id=grey_notification.id)
                grey_notification.telegram_message_id = message_id
                grey_zone_sent = bool(message_id)
            else:
                grey_zone_sent = send_telegram_message(grey_message)
        if not auto_submit:
            company = getattr(getattr(vacancy, "company", None), "name", None)
            message = build_vacancy_message(
                title=vacancy.role_title,
                company=company,
                location=vacancy.location,
                work_format=vacancy.work_format,
                score=score.score,
                threshold=auto_submit_threshold,
                resume_profile=profile.name,
                reason=review_reason,
                url=posting.application_url or posting.posting_url,
                platform=platform,
            )
            review_notification = None
            if notify:
                review_notification = self._notify_once("resume_selection_required", f"CV selection required: {vacancy.role_title}", f"Draft application created with suggested CV {profile.name}. {review_reason}. It will not be submitted automatically; review it in the application list and promote it to ready_for_submission to submit.")
            # Below the grey-zone floor the embedding model itself is saying this is
            # a weak match (e.g. a management/QA vacancy that merely mentions "AI
            # agents" in its description, with no real direction match); alerting
            # on every such draft regardless of confidence is what turned this into
            # noise. The draft is still created for review in the application list,
            # it just does not interrupt Telegram.
            worth_alerting = match_confidence >= settings.telegram_grey_zone_min
            if not grey_zone_sent and worth_alerting:
                if review_notification is not None:
                    message_id = send_telegram_message_with_button(message, notification_id=review_notification.id)
                    review_notification.telegram_message_id = message_id
                else:
                    send_telegram_message(message)
            return "review_draft"
        if notify:
            self._notify_once("submission_requires_auth", f"{platform} application prepared: {vacancy.role_title}", f"CV and draft Application are saved. {platform} submission is handled by the authenticated submit stage.")
        return "prepared"

    def process_open_vacancies(self) -> dict[str, int | str]:
        """Run every open vacancy through the full scoring/matching pipeline.

        This is used by the rebuild script and is idempotent: a vacancy that
        already has any Application is never prepared twice.
        """
        outcomes: dict[str, int] = {}
        vacancies = list(self.db.scalars(select(Vacancy).where(Vacancy.status == "open").order_by(Vacancy.id)))
        for vacancy in vacancies:
            posting = next((item for item in vacancy.postings if item.status == "confirmed"), None)
            if posting is None and vacancy.postings:
                posting = vacancy.postings[0]
            outcome = self._prepare_application(posting, vacancy, notify=False)
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
        report: dict[str, int | str] = {"vacancies_processed": len(vacancies)}
        for key, value in sorted(outcomes.items()):
            report[f"outcome_{key}"] = value
        return report

    def reevaluate_drafts(self) -> dict[str, int | str]:
        """Promote auto-created Djinni drafts when they now clear every gate.

        Drafts are never auto-submitted directly. Re-running scoring and
        semantic matching lets a draft created under older matching rules be
        promoted to ``ready_for_submission`` when the current evidence is
        confident and the score is at or above the configured threshold.
        """
        applications = list(self.db.scalars(select(Application).where(Application.status == "draft", Application.submission_platform == "djinni").order_by(Application.id)))
        profiles = list(self.db.scalars(select(ResumeProfile).where(ResumeProfile.status != "archived").order_by(ResumeProfile.id)))
        roles = list(self.db.scalars(select(RoleProfile).where(RoleProfile.enabled.is_(True))))
        search_profiles = list(self.db.scalars(select(SearchProfile).where(SearchProfile.enabled.is_(True))))
        facts = list(self.db.scalars(select(CandidateFact).where(CandidateFact.confirmed.is_(True))))
        outcomes: dict[str, int] = {"drafts_checked": len(applications)}
        threshold = settings.autonomous_auto_submit_min_score
        for application in applications:
            vacancy = self.db.get(Vacancy, application.vacancy_id)
            if vacancy is None or not (application.notes or "").startswith("Prepared automatically"):
                outcomes["skipped"] = outcomes.get("skipped", 0) + 1
                continue
            score = score_vacancy(vacancy, roles, profiles, facts)
            if not score.eligible:
                outcomes["not_eligible"] = outcomes.get("not_eligible", 0) + 1
                continue
            if search_profiles and not any(matches_search_profile(vacancy, item) and score.score >= item.min_score for item in search_profiles):
                outcomes["no_search_profile"] = outcomes.get("no_search_profile", 0) + 1
                continue
            matching = match_vacancy(self.db, vacancy)
            if matching.get("status") != "MATCHED":
                outcomes["semantic_review"] = outcomes.get("semantic_review", 0) + 1
                continue
            if score.score < threshold:
                outcomes["below_threshold"] = outcomes.get("below_threshold", 0) + 1
                continue
            confidence = _top_match_confidence(matching)
            if confidence <= settings.autonomous_auto_submit_min_confidence:
                outcomes["below_confidence"] = outcomes.get("below_confidence", 0) + 1
                continue
            previous = application.status
            application.status = "ready_for_submission"
            application.notes = f"{application.notes}; reevaluated score={score.score}; semantic=MATCHED; auto_submit_threshold={threshold}"
            self.db.add(ApplicationStatusHistory(
                application_id=application.id,
                from_status=previous,
                to_status="ready_for_submission",
                note=f"Draft re-evaluated: score={score.score} and semantic match is confident; promoted for Djinni submission",
            ))
            self.db.commit()
            outcomes["promoted"] = outcomes.get("promoted", 0) + 1
        return outcomes

    def _djinni_search_backfill_due(self) -> bool:
        interval = settings.djinni_search_backfill_interval_minutes
        if interval <= 0:
            return False
        last = self.db.scalar(
            select(func.max(AgentRun.started_at)).where(
                AgentRun.run_type == "djinni_search_backfill",
                AgentRun.status == "completed",
            )
        )
        if last is None:
            return True
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        return now - last >= timedelta(minutes=interval)

    def run_djinni_search_backfill(self) -> dict[str, int | str]:
        """Discover active Djinni vacancies older than the RSS window.

        Uses the public title search only; the normal evidence, scoring,
        location and confidence gates still decide what happens to every
        posting.
        """
        run = AgentRun(run_type="djinni_search_backfill", status="running")
        self.db.add(run)
        self.db.commit()
        summary: dict[str, int | str] = {}
        try:
            result = collect_postings(
                self.db,
                max_pages=settings.djinni_search_backfill_max_pages,
                max_new=settings.djinni_search_backfill_max_new_per_run,
            )
            summary.update(result.as_summary())
            ingested = 0
            prepared = 0
            conflicts = 0
            for parsed in result.postings:
                try:
                    parsed = self._resolve_placeholder_company(parsed)
                    vacancy, posting, _match_type, _warning = ingest_posting(parsed, self.db)
                except PostingIdentityConflict:
                    conflicts += 1
                    continue
                ingested += 1
                outcome = self._prepare_application(posting, vacancy)
                if outcome == "prepared":
                    prepared += 1
            summary["postings_ingested"] = ingested
            summary["applications_prepared"] = prepared
            summary["identity_conflicts"] = conflicts
            run.status = "completed"
            run.summary = summary
            run.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
            self.db.commit()
            return summary
        except Exception as exc:
            self.db.rollback()
            failed = self.db.get(AgentRun, run.id)
            if failed is not None:
                failed.status = "failed"
                failed.error = str(exc)
                failed.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
                self.db.commit()
            raise

    def _workatastartup_backfill_due(self) -> bool:
        interval = settings.workatastartup_backfill_interval_minutes
        if interval <= 0:
            return False
        last = self.db.scalar(
            select(func.max(AgentRun.started_at)).where(
                AgentRun.run_type == "workatastartup_backfill",
                AgentRun.status == "completed",
            )
        )
        if last is None:
            return True
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        return now - last >= timedelta(minutes=interval)

    async def run_workatastartup_backfill(self) -> dict[str, int | str]:
        """Discover AI engineering jobs at already-funded startups on Work at a Startup.

        Uses the dedicated authenticated Playwright profile; the normal
        evidence, scoring, location and confidence gates still decide what
        happens to every posting. There is no submission adapter for this
        platform, so every match stays a draft for manual application.
        """
        from app.sources.workatastartup_browser import (
            WorkAtStartupBrowserAdapter,
            WorkAtStartupBrowserConfig,
            workatastartup_browser_lock,
        )

        run = AgentRun(run_type="workatastartup_backfill", status="running")
        self.db.add(run)
        self.db.commit()
        summary: dict[str, int | str] = {}
        try:
            config = WorkAtStartupBrowserConfig(
                base_url=settings.workatastartup_browser_base_url,
                profile_dir=settings.workatastartup_browser_profile_dir,
                headless=settings.workatastartup_browser_headless,
                timeout_seconds=settings.workatastartup_browser_timeout_seconds,
                role=settings.workatastartup_role,
                role_type=settings.workatastartup_role_type,
                us_visa_not_required=settings.workatastartup_us_visa_not_required,
                company_stages=tuple(
                    stage.strip() for stage in settings.workatastartup_company_stages.split(",") if stage.strip()
                ),
            )
            async with workatastartup_browser_lock():
                async with WorkAtStartupBrowserAdapter(config) as adapter:
                    result = await adapter.collect_postings()
            summary["companies_seen"] = result.companies_seen
            summary["jobs_matched"] = result.jobs_matched
            summary["pages_scanned"] = result.pages_scanned
            ingested = 0
            prepared = 0
            conflicts = 0
            for parsed in result.postings:
                try:
                    vacancy, posting, _match_type, _warning = ingest_posting(parsed, self.db)
                except PostingIdentityConflict:
                    conflicts += 1
                    continue
                ingested += 1
                outcome = self._prepare_application(posting, vacancy)
                if outcome == "prepared":
                    prepared += 1
            summary["postings_ingested"] = ingested
            summary["applications_prepared"] = prepared
            summary["identity_conflicts"] = conflicts
            run.status = "completed"
            run.summary = summary
            run.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
            self.db.commit()
            return summary
        except Exception as exc:
            self.db.rollback()
            failed = self.db.get(AgentRun, run.id)
            if failed is not None:
                failed.status = "failed"
                failed.error = str(exc)
                failed.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
                self.db.commit()
            raise

    def run_once(self) -> dict[str, int | str]:
        """Run one cycle under a lock held on a dedicated database connection.

        A session-level advisory lock belongs to one physical connection. SQLAlchemy
        sessions return that connection to the pool on commit(), so unlocking through
        ``self.db`` could release the lock on a different connection. Keeping a
        dedicated autocommit connection for the whole cycle guarantees that the same
        connection acquires and releases the lock.
        """
        lock_conn = engine.connect().execution_options(isolation_level="AUTOCOMMIT")
        try:
            locked = bool(lock_conn.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": AUTONOMOUS_LOCK_KEY}))
            if not locked:
                return {"status": "skipped", "reason": "another autonomous cycle is already running"}
            try:
                return self._run_locked()
            finally:
                lock_conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": AUTONOMOUS_LOCK_KEY})
        finally:
            lock_conn.close()

    def _run_locked(self) -> dict[str, int | str]:
        interrupted = list(self.db.scalars(select(AgentRun).where(AgentRun.status == "running")))
        for previous in interrupted:
            previous.status = "failed"
            previous.error = "Recovered as interrupted on the next autonomous cycle"
            previous.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.db.commit()
        run = AgentRun(run_type="monitor_sources", status="running")
        self.db.add(run)
        self.db.commit()
        summary: dict[str, int | str] = {"sources_checked": 0, "adapters_available": 0, "postings_seen": 0, "postings_ingested": 0, "applications_prepared": 0, "notifications_created": 0}
        try:
            sources = list(self.db.scalars(select(JobSource).where(JobSource.enabled.is_(True)).order_by(JobSource.priority, JobSource.name)))
            processed_feeds: set[str] = set()
            for source in sources:
                summary["sources_checked"] = int(summary["sources_checked"]) + 1
                if source.collection_method == "manual":
                    continue
                if source.name.casefold() == "dou" and not settings.dou_automation_consent:
                    self._notify_once("source_consent_required", "DOU automation consent required", "DOU exposes a public RSS feed, but its rules restrict automated access without consent. Set DOU_AUTOMATION_CONSENT=true only after obtaining permission.")
                    summary["notifications_created"] = int(summary["notifications_created"]) + 1
                    continue
                source_name = source.name.casefold()
                adapter = None
                feed_url = (source.base_url or "").strip()
                if source.collection_method == "rss" and source_name == "dou":
                    feed_url = feed_url or DOUAdapter().feed_url
                    adapter = DOUAdapter(feed_url=feed_url)
                elif source.collection_method == "rss" and source_name == "djinni":
                    if "/rss" not in feed_url.casefold():
                        feed_url = DjinniAdapter().feed_url
                    adapter = DjinniAdapter(feed_url=feed_url)
                if adapter is not None:
                    if feed_url in processed_feeds:
                        continue
                    processed_feeds.add(feed_url)
                    summary["adapters_available"] = int(summary["adapters_available"]) + 1
                    try:
                        for parsed in adapter.parse_many(adapter.fetch(), source.base_url):
                            summary["postings_seen"] = int(summary["postings_seen"]) + 1
                            try:
                                parsed = self._resolve_placeholder_company(parsed)
                                _vacancy, _posting, _match_type, _warning = ingest_posting(parsed, self.db)
                                summary["postings_ingested"] = int(summary["postings_ingested"]) + 1
                                outcome = self._prepare_application(_posting, _vacancy)
                                if outcome == "prepared":
                                    summary["applications_prepared"] = int(summary.get("applications_prepared", 0)) + 1
                                elif outcome == "review_draft":
                                    summary["review_drafts"] = int(summary.get("review_drafts", 0)) + 1
                            except PostingIdentityConflict as exc:
                                self._notify_once("posting_identity_conflict", "DOU posting identity conflict", str(exc))
                                summary["notifications_created"] = int(summary["notifications_created"]) + 1
                    except Exception as exc:
                        self._notify_once("source_fetch_failed", f"Source fetch failed: {source.name}", str(exc))
                        summary["notifications_created"] = int(summary["notifications_created"]) + 1
                    continue
                # A source is only considered available when a real adapter is registered.
                self._notify_once(
                    "source_adapter_required",
                    f"Source adapter required: {source.name}",
                    f"{source.name} is enabled but has no connected SourceAdapter. No listings were fetched or invented.",
                )
                summary["notifications_created"] = int(summary["notifications_created"]) + 1
            if settings.djinni_search_backfill_enabled and self._djinni_search_backfill_due():
                try:
                    backfill = self.run_djinni_search_backfill()
                    summary["djinni_search_backfill"] = backfill
                except Exception as exc:  # noqa: BLE001 - search backfill must not stop the cycle
                    summary["djinni_search_backfill_error"] = str(exc)
            stored = self.process_open_vacancies()
            summary["stored_vacancies_checked"] = stored["vacancies_processed"]
            if stored.get("outcome_prepared"):
                summary["stored_applications_prepared"] = int(stored["outcome_prepared"])
            draft_review = self.reevaluate_drafts()
            if draft_review.get("promoted"):
                summary["drafts_promoted"] = int(draft_review["promoted"])
            confidence_backfill = backfill_application_confidence(self.db)
            if confidence_backfill.get("confidence_backfilled"):
                summary["grey_zone_confidence_backfilled"] = int(confidence_backfill["confidence_backfilled"])
            if send_grey_zone_backfill_digest(self.db):
                summary["grey_zone_digest_sent"] = 1
            run.status = "completed"
            run.summary = summary
            run.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
            self.db.commit()
            return summary
        except Exception as exc:
            self.db.rollback()
            run.status = "failed"
            run.error = str(exc)
            run.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
            self.db.add(run)
            self.db.commit()
            raise

