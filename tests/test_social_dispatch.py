import pytest

import mcp_server


def test_dispatch_executes_discovered_social_skill(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mcp_server, "_INCLUDE_DIRS", frozenset({"social"}))
    monkeypatch.setattr(mcp_server, "_SKILL_CATALOG", mcp_server._discover_skills())

    result = mcp_server.snowdrop_execute(
        "multi_book_influence_tracker",
        {
            "agent_id": "agent-42",
            "interactions": [
                {
                    "platform": "discord", "post_id": "thread-1",
                    "replies_count": 0, "citations_count": 0, "sentiment_impact": 0,
                },
                {
                    "platform": "twitter", "post_id": "tweet-1",
                    "replies_count": 500, "citations_count": 200, "sentiment_impact": 1,
                },
            ],
        },
    )

    assert result["status"] == "success"
    assert result["agent_id"] == "agent-42"
    assert result["influence_score"] == 64.6429
    assert result["by_platform"]["discord"]["influence_score"] == 10
    assert result["by_platform"]["twitter"]["influence_score"] == 100
    assert [item["post_id"] for item in result["top_interactions"]] == ["tweet-1", "thread-1"]
