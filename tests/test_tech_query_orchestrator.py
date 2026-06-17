import json

from app import config
from app.pipeline.tech_query_orchestrator import run_tech_query


def test_run_tech_query_returns_expected_evaluation(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(config.settings, "OPENAI_API_KEY", "")
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(
        json.dumps(
            {
                "supported_tech": {"Java": {"min_version": "21"}},
                "unsupported_tech": {},
            }
        ),
        encoding="utf-8",
    )

    result = run_tech_query("Java 21", policy_path=policy_path)

    assert result == "✅ Supported: Java 21 is supported and ready for cloud migration"


def test_run_tech_query_raises_for_missing_policy_file(tmp_path) -> None:
    missing_path = tmp_path / "missing-policy.json"

    try:
        run_tech_query("Java 21", policy_path=missing_path)
        assert False, "Expected FileNotFoundError"
    except FileNotFoundError as exc:
        assert "Policy JSON not found" in str(exc)
