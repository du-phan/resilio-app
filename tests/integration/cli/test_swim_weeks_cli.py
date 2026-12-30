"""Coordinated synthetic pool planning with a retained running plan and history."""

import json
import shutil
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

import httpx
import pytest
from typer.testing import CliRunner

from resilio.cli import app
from resilio.core.config import load_config
from resilio.core.planning.artifacts import archive_path
from resilio.core.planning.errors import PlanOperationError
from resilio.core.planning.macro_context import create_macro_planning_context
from resilio.core.planning.service import (
    apply_approved_week,
    approve_current_plan,
    approve_week_application,
    create_macro_plan,
    load_planning_aggregate,
)
from resilio.core.planning.swim_allocation import validate_running_week_with_pool
from resilio.core.profile.repository import ProfileRepository
from resilio.core.workout_publication.manifest import PUBLICATION_MANIFEST_PATH
from resilio.core.workout_publication.semantics import provider_workout_semantics
from resilio.integrations.intervals_icu.client import IntervalsIcuClient
from resilio.integrations.intervals_icu.errors import IntervalsTransportError
from resilio.schemas.plan_history import PlanClosureDisposition
from resilio.schemas.planning.weeks import WeekPlan
from tests.progression_helpers import bind_test_candidate
from tests.unit import test_planning_lifecycle as running
from tests.unit.run_publication_workflow_support import _targetless_run

repo = running.repo

FIRST_MONDAY = date(2026, 7, 27)
SECOND_MONDAY = date(2026, 8, 3)
COURSE = {"length": 25, "unit": "m"}


class FixtureClock(datetime):
    current = datetime(2026, 7, 26, 15, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):
        return cls.current


class FixtureDate(date):
    @classmethod
    def today(cls):
        return FixtureClock.current.astimezone(ZoneInfo("Europe/Paris")).date()


def _cli(*arguments, success=True):
    result = CliRunner().invoke(app, list(arguments))
    assert (result.exit_code == 0) is success, (result.output, result.exception)
    return json.loads(result.stdout)


def _write(path, payload):
    path.write_text(json.dumps(payload))
    return str(path)


def _startup_running_history(repo, tmp_path):
    ProfileRepository(repo).update(
        {
            "athlete_managed_sports": [
                {
                    "sport_name": "swim",
                    "participation_pattern": {
                        "kind": "flexible_weekly",
                        "expected_sessions_per_week": 2,
                    },
                    "typical_session_duration_minutes": 30,
                    "athlete_reported_typical_intensity": "easy",
                }
            ]
        }
    )
    running._create_approved_macro(repo, tmp_path)
    closed = running._close_test_plan(
        repo,
        effective_end_date=date(2026, 7, 26),
        evidence_as_of_date=date(2026, 7, 26),
        closed_at_utc=datetime(2026, 7, 26, 12, 5, tzinfo=timezone.utc),
        disposition=PlanClosureDisposition.NEVER_STARTED,
    )
    create_macro_planning_context(
        repo,
        evidence_as_of_date=date(2026, 7, 26),
        intended_plan_start_date=FIRST_MONDAY,
        generated_at_utc=datetime(2026, 7, 26, 12, 15, tzinfo=timezone.utc),
        current_local_date=date(2026, 7, 26),
    )
    create_macro_plan(
        repo,
        running._draft(closed.active_vdot_approval_id),
        created_at_utc=datetime(2026, 7, 26, 12, 16, tzinfo=timezone.utc),
    )
    approve_current_plan(repo, approved_at_utc=datetime(2026, 7, 26, 12, 20, tzinfo=timezone.utc))
    running_file = tmp_path / "run-week.json"
    running._write_application(running_file, repo=repo)
    payload = json.loads(running_file.read_text())
    payload["other_sport_considerations"] = [
        {
            "sport_name": "swim",
            "recent_activity_ids": [],
            "effects_on_running_plan": ["run_day_placement"],
            "rationale": "The confirmed two easy pool sessions fit around this exact running week.",
        }
    ]
    _write(running_file, payload)
    approved_at = datetime(2026, 7, 26, 13, tzinfo=timezone.utc)
    bind_test_candidate(repo, running_file, kind="week", at=approved_at)
    approve_week_application(repo, running_file, approved_at_utc=approved_at)
    apply_approved_week(repo, running_file, applied_at_utc=approved_at)


def _provider_activity(activity_id, day, sport, distance, *, length_count=None):
    local = datetime.combine(day, time(10), tzinfo=ZoneInfo("Europe/Paris"))
    payload = {
        "id": activity_id,
        "type": sport,
        "name": f"Synthetic {sport}",
        "start_date": local.astimezone(timezone.utc).isoformat(),
        "start_date_local": local.isoformat(),
        "timezone": "Europe/Paris",
        "elapsed_time": 300,
        "moving_time": 140,
        "distance": distance,
        "source": "GARMIN_CONNECT",
    }
    if length_count is not None:
        payload.update(pool_length=25, lengths=length_count)
        payload["icu_intervals"] = [
            {
                "id": 101,
                "type": "WORK",
                "start_time": 0,
                "end_time": 38,
                "elapsed_time": 38,
                "moving_time": 38,
                "distance": 25,
            },
            {
                "id": 102,
                "type": "RECOVERY",
                "start_time": 38,
                "end_time": 83,
                "elapsed_time": 45,
                "moving_time": 0,
                "distance": 0,
            },
        ]
    return payload


class SyntheticIntervals:
    def __init__(self):
        self.activities = {"i-run": _provider_activity("i-run", date(2026, 7, 24), "Run", 900)}
        self.requests = []
        self.event_failure = False
        self.event_distance_meters = 25

    def __call__(self, request):
        self.requests.append((request.method, request.url.path))
        assert request.method == "GET"
        path = request.url.path.removeprefix("/api/v1")
        if path in {"/athlete/0", "/athlete/fixture/connections"}:
            return httpx.Response(200, json={"id": "fixture", "timezone": "Europe/Paris"})
        if path == "/athlete/fixture/sport-settings":
            return httpx.Response(200, json=[{"id": 7, "types": ["Swim"]}])
        if path == "/athlete/fixture/wellness":
            rows = (
                [{"id": "2026-08-02", "fatigue": 4}]
                if FixtureDate.today() >= date(2026, 8, 2)
                else []
            )
            return httpx.Response(200, json=rows)
        if path == "/athlete/fixture/activities":
            oldest = request.url.params["oldest"]
            newest = request.url.params["newest"]
            rows = [
                row
                for row in self.activities.values()
                if oldest <= row["start_date_local"][:10] <= newest
            ]
            return httpx.Response(
                200, json=sorted(rows, key=lambda row: row["start_date"], reverse=True)
            )
        if path.startswith("/athlete/fixture/activities/"):
            assert request.url.params["intervals"] == "true"
            ids = path.rsplit("/", 1)[1].split(",")
            return httpx.Response(200, json=[self.activities[activity_id] for activity_id in ids])
        if path == "/athlete/0/events/71":
            if self.event_failure:
                return httpx.Response(503)
            return httpx.Response(
                200,
                json={
                    "id": 71,
                    "type": "Swim",
                    "category": "WORKOUT",
                    "uid": "fixture-only",
                    "description": "pool length: 25m\n- 25mtr Freestyle\n- 30s rest",
                    "workout_doc": {
                        "steps": [
                            {"distance": self.event_distance_meters, "intensity": "active"},
                            {"duration": 30, "intensity": "rest"},
                        ]
                    },
                },
            )
        raise AssertionError(f"Unexpected synthetic provider route {path}")


def _connect_synthetic_intervals(monkeypatch, provider, tmp_path, *, archive="data/activities"):
    (tmp_path / archive).mkdir(mode=0o700, exist_ok=True)
    (tmp_path / "config").mkdir()
    (tmp_path / "config/settings.yaml").write_text(
        f"paths:\n  activities_dir: '{archive}'\n"
        "intervals_icu:\n  history_start_date: '2026-07-20'\n  max_read_attempts: 2\n"
    )

    def configured_fixture(root, *, environment=None):
        return load_config(root, environment={"INTERVALS_ICU_API_KEY": "synthetic-only"})

    def fixture_client(config):
        return IntervalsIcuClient(
            config, transport=httpx.MockTransport(provider), sleeper=lambda _: None
        )

    monkeypatch.setattr("resilio.cli.commands.auth.load_config", configured_fixture)
    monkeypatch.setattr("resilio.api.sync.load_config", configured_fixture)
    monkeypatch.setattr("resilio.cli.commands.auth.IntervalsIcuClient", fixture_client)
    monkeypatch.setattr("resilio.api.sync.IntervalsIcuClient", fixture_client)
    monkeypatch.setattr("resilio.core.planning.audit.datetime", FixtureClock)
    monkeypatch.setattr("resilio.api.sync.date", FixtureDate)
    return fixture_client(configured_fixture(tmp_path))


def _pool_profile(tmp_path, *, confirm_budget=True):
    return _write(
        tmp_path / "pool-profile.json",
        {
            "existing_swim_expectation_covers_pool": confirm_budget,
            "swim": {
                "adult_confirmed": True,
                "declared_level": "improver",
                "lane_competency": "repeatable_freestyle",
                "goal": {
                    "kind": "freestyle_endurance",
                    "description": "Swim more lengths without strain",
                },
                "course": COURSE,
                "supervised_pool_access": True,
                "available_weekdays": ["monday", "friday"],
                "maximum_sessions_per_week": 2,
                "session_limit_minutes": 25,
                "comfortable_repeat_lengths": 1,
                "comfortable_session_lengths": 6,
                "comfortable_sessions_per_week": 2,
                "confirmation_reference": "Athlete confirmed access, dose, and shared swim budget",
            },
        },
    )


def _pool_review(monday, *options):
    return _cli(
        "coach",
        "create-swim-context",
        "--week-start",
        str(monday),
        "--as-of",
        str(FixtureDate.today()),
        *options,
    )["data"]


def _pool_week(tmp_path, monday, review, repetitions, reason):
    return _write(
        tmp_path / f"pool-week-{monday}.json",
        {
            "week_start": str(monday),
            "context_reference": review["reference"],
            "decision_reason": reason,
            "sessions": [
                {
                    "time_limit_minutes": 20,
                    "sets": [
                        {
                            "purpose": "endurance",
                            "stroke": "freestyle",
                            "repeat_lengths": 1,
                            "repetitions": repetitions,
                            "rest_seconds_between_repeats": 45,
                            "effort": "easy",
                        }
                    ],
                }
                for _ in range(2)
            ],
        },
    )


def _week_file_command(action, path, *, success=True):
    namespace = "approvals" if action == "approve-week" else "plan"
    return _cli(namespace, action, "--sport", "swim", "--file", path, success=success)


def _pool_report(tmp_path, evidence, *, recovery="not_recovered", course=COURSE):
    return _write(
        tmp_path / "pool-recovery.json",
        {
            "reported_on": str(FixtureDate.today()),
            "recovery": recovery,
            "confirmation_reference": "Athlete reviewed completed work and recovery",
            "sessions": [
                {
                    "local_activity_id": item["local_activity_id"],
                    "performance_evidence_sha256": item["performance_evidence_sha256"],
                    "course": course,
                    "stroke": "freestyle",
                    "completed_lengths": 3,
                    "easy_and_controlled": True,
                    "timing_source": "wall_clock",
                    "start_type": "push",
                    "equipment": "none",
                    "repeats": [
                        {"lengths": 1, "swimming_seconds": 38, "rest_seconds_after": 45},
                        {"lengths": 1, "swimming_seconds": 39},
                    ],
                }
                for item in evidence["context"]["completed_swims"]
                if item["source_sport_type"] == "Swim"
            ],
        },
    )


def test_adaptive_swim_weeks_through_cli_retain_running_authority(repo, monkeypatch, tmp_path):
    _startup_running_history(repo, tmp_path)
    monkeypatch.setattr(FixtureClock, "current", datetime(2026, 7, 26, 15, tzinfo=timezone.utc))
    provider = SyntheticIntervals()
    client = _connect_synthetic_intervals(monkeypatch, provider, tmp_path)
    assert _cli("auth", "status")["data"]["authenticated"]
    assert _cli("sync")["data"]["activities_created"] == 1
    running_state = load_planning_aggregate(repo)
    archive = repo.resolve_path(archive_path(running_state.closed_plan_references[0].plan_id))
    closed_bytes = archive.read_bytes()
    backup = tmp_path / "pre-swim-backup"
    shutil.copytree(tmp_path / "data", backup)

    _cli("profile", "confirm-swim", "--file", _pool_profile(tmp_path))
    assert _cli("profile", "get")["data"]["swim"]["goal"]["kind"] == "freestyle_endurance"
    review = _pool_review(FIRST_MONDAY)
    assert review["context"]["completed_swims"] == []
    assert review["context"]["run_allocation"]["eligible_pool_days"] == ["monday", "friday"]
    first = _pool_week(
        tmp_path, FIRST_MONDAY, review, 4, "Start with eight easy lengths across two swims."
    )
    _week_file_command("approve-week", first)
    first_applied = _week_file_command("apply-week", first)["data"]
    assert first_applied["status"] == "applied"
    conflict = tmp_path / "conflicting-run-week.json"
    running._write_application(conflict, repo=repo)
    run_payload = json.loads(conflict.read_text())
    run_payload["running_workouts"][0]["date"] = str(FIRST_MONDAY)
    run_payload["other_sport_considerations"] = [
        {
            "sport_name": "swim",
            "recent_activity_ids": [],
            "effects_on_running_plan": ["run_day_placement"],
            "rationale": "The run candidate attempts to move onto an eligible pool day.",
        }
    ]
    _write(conflict, run_payload)
    bind_test_candidate(repo, conflict, kind="week", at=FixtureClock.current)
    blocked = _cli("plan", "validate-week", "--file", str(conflict), success=False)
    assert "eligible days" in blocked["message"]

    monkeypatch.setattr(FixtureClock, "current", datetime(2026, 8, 2, 15, tzinfo=timezone.utc))
    provider.activities.update(
        {
            "i-pool-1": _provider_activity("i-pool-1", FIRST_MONDAY, "Swim", 75, length_count=3),
            "i-pool-2": _provider_activity(
                "i-pool-2", date(2026, 7, 31), "Swim", 75, length_count=3
            ),
            "i-water": _provider_activity("i-water", date(2026, 8, 1), "OpenWaterSwim", 200),
        }
    )
    assert _cli("sync")["data"]["activities_created"] == 3
    evidence = _pool_review(SECOND_MONDAY)
    assert [row["source_sport_type"] for row in evidence["context"]["completed_swims"]] == [
        "Swim",
        "Swim",
        "OpenWaterSwim",
    ]
    assert (
        evidence["context"]["completed_swims"][0]["pool_observation"]["reported_pool_length"] == 25
    )
    with_report = _pool_review(SECOND_MONDAY, "--report", _pool_report(tmp_path, evidence))
    attempted_hold = _pool_week(
        tmp_path, SECOND_MONDAY, with_report, 4, "Repeat the prior prescription."
    )
    rejected = _week_file_command("validate-week", attempted_hold, success=False)
    assert "Reduce the swim dose" in rejected["message"]
    reason = (
        "Both swims ended after three lengths and recovery was poor. Reduce to two lengths each."
    )
    second = _pool_week(tmp_path, SECOND_MONDAY, with_report, 2, reason)
    _week_file_command("approve-week", second)
    provider.activities["i-pool-1"]["moving_time"] = 139
    assert _cli("sync")["data"]["activities_updated"] == 1
    rejected = _week_file_command("apply-week", second, success=False)
    assert "evidence changed" in rejected["message"]
    updated = _pool_review(
        SECOND_MONDAY,
        "--report",
        _write(
            tmp_path / "refresh.json",
            {
                "reported_on": str(FixtureDate.today()),
                "recovery": "not_recovered",
                "sessions": [],
                "confirmation_reference": "Athlete reconfirmed incomplete recovery after sync",
            },
        ),
    )
    updated = _pool_review(SECOND_MONDAY, "--report", _pool_report(tmp_path, updated))
    second = _pool_week(tmp_path, SECOND_MONDAY, updated, 2, reason)
    _week_file_command("approve-week", second)
    event = client.get_event(71)
    assert event.workout_doc is not None
    expected_steps = provider_workout_semantics(event.workout_doc)
    assert "pool_length" not in event.workout_doc.model_dump()
    provider.event_distance_meters = 50
    drifted = client.get_event(71)
    assert drifted.workout_doc is not None
    assert provider_workout_semantics(drifted.workout_doc) != expected_steps
    assert (
        _cli("workout", "capabilities", "--sport", "swim")["data"]["provider_acceptance"]
        == "unavailable"
    )
    provider.event_failure = True
    with pytest.raises(IntervalsTransportError):
        client.get_event(71)
    applied = _week_file_command("apply-week", second)["data"]
    duplicate = _week_file_command("apply-week", second)["data"]
    assert duplicate["status"] == "already_applied"
    assert duplicate["workout_ids"] == applied["workout_ids"]
    assert duplicate["week"]["proposal"]["decision_reason"] == reason
    assert applied["provider_acceptance"] == "unavailable"
    assert applied["device_receipt"] == "unverified"
    final = load_planning_aggregate(repo)
    assert final.active_plan == running_state.active_plan
    assert final.closed_plan_references == running_state.closed_plan_references
    assert len(final.swim.applied) == 2
    assert archive.read_bytes() == closed_bytes
    weeks = _cli("coach", "history", "--as-of", "2026-08-02", "--weeks", "2")["data"]["weeks"]
    assert len(weeks) == 2
    exposure = [
        item for item in weeks[-1]["other_sport_exposure_by_sport"] if item["sport"] == "swim"
    ]
    assert len(exposure) == 1
    assert exposure[0]["session_count"] == 3
    assert all(method == "GET" for method, _ in provider.requests)
    assert not repo.resolve_path(PUBLICATION_MANIFEST_PATH).exists()
    client.close()

    shutil.move(tmp_path / "data", tmp_path / "post-swim-fixture")
    shutil.copytree(backup, tmp_path / "data")
    restored = load_planning_aggregate(repo)
    assert restored == running_state
    assert archive.read_bytes() == closed_bytes
    assert "swim" not in _cli("profile", "get")["data"]


def test_swim_context_reads_configured_archive_and_reconciles_old_pool_record(
    repo, monkeypatch, tmp_path
):
    monkeypatch.setattr(FixtureClock, "current", datetime(2026, 7, 26, 15, tzinfo=timezone.utc))
    provider = SyntheticIntervals()
    pool = _provider_activity("i-legacy-pool", date(2026, 7, 25), "Swim", 75)
    provider.activities[pool["id"]] = pool
    with _connect_synthetic_intervals(
        monkeypatch, provider, tmp_path, archive="data/alternate-activities"
    ):
        assert _cli("sync")["data"]["activities_created"] == 2
        _cli("profile", "confirm-swim", "--file", _pool_profile(tmp_path, confirm_budget=False))
        before = _pool_review(FIRST_MONDAY)["context"]["completed_swims"]
        assert len(before) == 1
        assert before[0]["pool_observation"] is None
        pool.update(pool_length=25, lengths=3)
        assert _cli("sync")["data"]["activities_updated"] == 1
        after = _pool_review(FIRST_MONDAY)["context"]["completed_swims"]
        assert len(after) == 1
        assert after[0]["local_activity_id"] == before[0]["local_activity_id"]
        assert after[0]["pool_observation"]["reported_length_count"] == 3


def test_swim_first_week_accepts_later_run_only_with_current_shared_budget(
    repo, monkeypatch, tmp_path
):
    monkeypatch.setattr(FixtureClock, "current", datetime(2026, 7, 26, 15, tzinfo=timezone.utc))
    monkeypatch.setattr("resilio.core.planning.audit.datetime", FixtureClock)
    _cli("profile", "confirm-swim", "--file", _pool_profile(tmp_path, confirm_budget=False))
    review = _pool_review(FIRST_MONDAY)
    path = _pool_week(tmp_path, FIRST_MONDAY, review, 4, "Start with easy pool work.")
    _week_file_command("approve-week", path)
    _week_file_command("apply-week", path)
    state = load_planning_aggregate(repo)
    repository = ProfileRepository(repo)
    run_week = WeekPlan.model_validate(
        {
            "week_number": 1,
            "phase": "base",
            "start_date": FIRST_MONDAY,
            "end_date": date(2026, 8, 2),
            "target_run_volume_meters": 1500,
            "workout_structure_hints": running._hints(),
            "running_workouts": [_targetless_run("run_fixture", date(2026, 7, 29))],
        }
    )
    with pytest.raises(PlanOperationError, match="swim expectation"):
        validate_running_week_with_pool(repo, state, repository.load(), run_week)
    sport = {
        "sport_name": "swim",
        "participation_pattern": {"kind": "flexible_weekly", "expected_sessions_per_week": 2},
        "typical_session_duration_minutes": 30,
        "athlete_context_note": "The two pool sessions",
    }
    repository.update({"athlete_managed_sports": [sport]})
    _cli("profile", "confirm-swim", "--file", _pool_profile(tmp_path))
    validate_running_week_with_pool(repo, state, repository.load(), run_week)
    repository.update({"athlete_managed_sports": [sport | {"athlete_context_note": "Lake swims"}]})
    with pytest.raises(PlanOperationError, match="swim expectation"):
        validate_running_week_with_pool(repo, state, repository.load(), run_week)
    later_review = _pool_review(SECOND_MONDAY)
    assert later_review["context"]["run_allocation"]["blocker"] is not None


def test_unresolved_poor_recovery_follows_the_swimmer_to_a_different_week(
    repo, monkeypatch, tmp_path
):
    monkeypatch.setattr(FixtureClock, "current", datetime(2026, 7, 26, 15, tzinfo=timezone.utc))
    monkeypatch.setattr("resilio.core.planning.audit.datetime", FixtureClock)
    _cli("profile", "confirm-swim", "--file", _pool_profile(tmp_path, confirm_budget=False))
    first = _pool_review(FIRST_MONDAY)
    _pool_review(FIRST_MONDAY, "--report", _pool_report(tmp_path, first))
    next_review = _pool_review(SECOND_MONDAY)
    next_week = _pool_week(tmp_path, SECOND_MONDAY, next_review, 2, "Try easy lengths next week.")
    error = _week_file_command("validate-week", next_week, success=False)
    assert "Review recovery" in error["message"]
    blocked = _cli(
        "coach",
        "create-swim-context",
        "--week-start",
        str(SECOND_MONDAY),
        "--as-of",
        str(FixtureDate.today()),
        "--report",
        _pool_report(tmp_path, next_review, recovery="unknown"),
        success=False,
    )
    assert "recovery confirmation" in blocked["message"]
