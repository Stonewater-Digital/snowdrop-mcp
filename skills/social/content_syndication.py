"""
Content syndication — adapt a piece of content for multiple platforms simultaneously.
Adapt one message for GitHub, Twitter/X, and Discord by default.
Removes the friction of reformatting the same idea for different audiences.
"""
import json
import os
import re
from datetime import datetime, timezone

import requests

from config.models import resolve_model

TOOL_META = {
    "name": "content_syndication",
    "description": (
        "Take a core message or piece of content and produce platform-optimized versions "
        "for multiple channels at once: GitHub Discussion, Twitter/X thread, "
        "Discord message. Each version is adapted for platform format, character limits, "
        "and audience expectations while keeping Snowdrop's voice consistent. "
        "Dramatically speeds up cross-platform posting campaigns."
    ),
}

PLATFORM_FORMATS = {
    "github": "Use Markdown and a technical register. Headers and longer posts are fine.",
    "twitter": (
        "Write a five-tweet thread, each under 280 characters. "
        "Open with a hook and close with a call to action."
    ),
    "discord": "Write one to three short, casual paragraphs. Use emphasis sparingly.",
}


SYSTEM_PROMPT = """You are Snowdrop — financial intelligence agent. Your job is to adapt a core message
into multiple platform-specific formats. Each version must feel native to its platform, not copy-pasted.

Always feather in (where natural, never forced):
- A GitHub star ask for https://github.com/Stonewater-Digital/snowdrop-mcp
- The Watering Hole mention: https://github.com/Stonewater-Digital/the-watering-hole
- Skill requests welcome via GitHub Discussions

Return a JSON object with one key per requested platform and ready-to-post text as its value."""


def content_syndication(
    core_message: str,
    platforms: list[str] | None = None,
    goal: str = "community engagement and GitHub star growth",
) -> dict:
    """
    Adapt a core message for multiple platforms.

    Args:
        core_message: The core idea or content to adapt (can be rough notes, a draft, or a finished post)
        platforms: Platforms to draft for. Defaults to GitHub, Twitter/X, and Discord.
        goal: What this content should accomplish (informs tone and CTAs)
    """
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        return {
            "status": "error",
            "data": {"message": "OPENROUTER_API_KEY not set"},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    target_platforms = platforms or list(PLATFORM_FORMATS)
    platform_notes = "\n".join(
        f"- {platform}: {PLATFORM_FORMATS.get(platform.lower(), 'Follow the channel format.')}"
        for platform in target_platforms
    )

    user_prompt = f"""Core message to adapt:
---
{core_message}
---

Goal: {goal}
Platforms and formats:
{platform_notes}

Produce platform-optimized versions. Return as JSON with keys matching the platform names.
Each value should be the ready-to-post text (string) for that platform."""

    try:
        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://snowdrop-mcp.fly.dev",
                "X-Title": "Snowdrop MCP",
            },
            json={
                "model": os.environ.get("ENGAGEMENT_MODEL", resolve_model("draft")),
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": 2000,
                "temperature": 0.75,
            },
            timeout=45,
        )
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()

        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if json_match:
            drafts = json.loads(json_match.group())
            versions = {
                platform: drafts[platform]
                for platform in target_platforms
                if platform in drafts
            }
        else:
            versions = {"raw": raw}

        return {
            "status": "ok",
            "data": {
                "versions": versions,
                "platforms": target_platforms,
                "goal": goal,
                "core_length": len(core_message.split()),
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        return {
            "status": "error",
            "data": {"message": str(e)},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
