import json
from datetime import datetime, timezone

from typer.testing import CliRunner

from resilio.cli import app
from resilio.core.local_dates import athlete_local_date
from resilio.utils.dates import get_next_monday


def test_swim_confirmation_reloads_without_running_setup(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "AGENTS.md").touch()
    confirmation = tmp_path / "pool-profile.json"
    confirmation.write_text(
        json.dumps(
            {
                "athlete_name": "Alix",
                "training_timezone": "Europe/Paris",
                "swim": {
                    "adult_confirmed": True,
                    "declared_level": "improver",
                    "lane_competency": "repeatable_freestyle",
                    "goal": {"kind": "freestyle_endurance", "description": "Swim more easily"},
                    "course": {"length": 25, "unit": "m"},
                    "supervised_pool_access": True,
                    "available_weekdays": ["tuesday", "saturday"],
                    "maximum_sessions_per_week": 2,
                    "session_limit_minutes": 30,
                    "comfortable_repeat_lengths": 1,
                    "comfortable_session_lengths": 8,
                    "confirmation_reference": "Athlete confirmed this swim profile",
                },
            }
        )
    )
    runner = CliRunner()
    confirmed = runner.invoke(app, ["profile", "confirm-swim", "--file", str(confirmation)])
    assert confirmed.exit_code == 0, confirmed.output
    reloaded = runner.invoke(app, ["profile", "get"])
    assert reloaded.exit_code == 0, reloaded.output
    profile = json.loads(reloaded.output)["data"]
    assert profile["swim"]["declared_level"] == "improver"
    assert profile["swim"]["goal"]["kind"] == "freestyle_endurance"
    assert profile["constraints"]["maximum_run_days_per_week"] == 0
    assert not (tmp_path / "data/plans/planning_state.yaml").exists()

    today = athlete_local_date("Europe/Paris", now_utc=datetime.now(timezone.utc))
    monday = get_next_monday(today)
    review = runner.invoke(
        app,
        ["coach", "create-swim-context", "--week-start", str(monday), "--as-of", str(today)],
    )
    assert review.exit_code == 0, review.output
    data = json.loads(review.output)["data"]
    assert data["context"]["completed_swims"] == []
    assert data["context"]["training_route"] == "pool_week"
    proposal = tmp_path / "pool-week.json"
    proposal.write_text(
        json.dumps(
            {
                "week_start": str(monday),
                "context_reference": data["reference"],
                "decision_reason": "Start with an easy set inside the confirmed comfortable dose.",
                "sessions": [
                    {
                        "time_limit_minutes": 20,
                        "sets": [
                            {
                                "purpose": "endurance",
                                "stroke": "freestyle",
                                "repeat_lengths": 1,
                                "repetitions": 4,
                                "rest_seconds_between_repeats": 30,
                                "effort": "easy",
                            }
                        ],
                    }
                ],
            }
        )
    )
    args = ["--sport", "swim", "--file", str(proposal)]
    approval = runner.invoke(app, ["approvals", "approve-week", *args])
    assert approval.exit_code == 0, approval.output
    unchanged = proposal.read_bytes()
    proposal.write_bytes(unchanged + b"\n")
    changed = runner.invoke(app, ["plan", "apply-week", *args])
    assert changed.exit_code != 0
    proposal.write_bytes(unchanged)
    persisted_before_apply = (tmp_path / "data/plans/planning_state.yaml").read_bytes()

    def interrupt_commit(*_args):
        raise OSError("Synthetic failure before the local commit")

    with monkeypatch.context() as patch:
        patch.setattr("resilio.core.planning.swim_weeks.persist_planning_state", interrupt_commit)
        interrupted = runner.invoke(app, ["plan", "apply-week", *args])
        assert interrupted.exit_code != 0
    assert (tmp_path / "data/plans/planning_state.yaml").read_bytes() == persisted_before_apply
    applied = runner.invoke(app, ["plan", "apply-week", *args])
    assert applied.exit_code == 0, applied.output
    assert json.loads(applied.output)["data"]["status"] == "applied"
    state = tmp_path / "data/plans/planning_state.yaml"
    committed = state.read_bytes()
    duplicate = runner.invoke(app, ["plan", "apply-week", *args])
    assert duplicate.exit_code == 0, duplicate.output
    assert json.loads(duplicate.output)["data"]["status"] == "already_applied"
    assert state.read_bytes() == committed
