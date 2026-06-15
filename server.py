#!/usr/bin/env python3
"""Basecamp 2 (BCX) read-only MCP server."""

import os
import sys
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv(Path(__file__).parent / ".env")

ACCOUNT_ID = os.environ.get("BC2_ACCOUNT_ID")
USERNAME = os.environ.get("BC2_USERNAME")
PASSWORD = os.environ.get("BC2_PASSWORD")
USER_AGENT = os.environ.get("USER_AGENT", "Basecamp Classic MCP (tech@indulge.digital)")

if not ACCOUNT_ID:
    sys.exit("BC2_ACCOUNT_ID is required")
if not USERNAME or not PASSWORD:
    sys.exit("BC2_USERNAME and BC2_PASSWORD are required")

BASE_URL = f"https://basecamp.com/{ACCOUNT_ID}/api/v1"

_client = httpx.Client(
    auth=(USERNAME, PASSWORD),
    headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    timeout=30.0,
    follow_redirects=True,
)

mcp = FastMCP("basecamp-classic")


def _get(path: str, **params: Any) -> Any:
    clean = {k: v for k, v in params.items() if v is not None}
    r = _client.get(f"{BASE_URL}{path}", params=clean or None)
    if r.status_code == 401:
        raise RuntimeError("Basecamp authentication failed. Check BC2_USERNAME/BC2_PASSWORD.")
    if r.status_code == 403:
        raise RuntimeError(f"Forbidden: no access to {path}")
    if r.status_code == 404:
        raise RuntimeError(f"Not found: {path}")
    if r.status_code == 429:
        raise RuntimeError("Basecamp rate limit hit. Wait 10s and retry.")
    r.raise_for_status()
    return r.json() if r.content else None


@mcp.tool()
def list_projects(include_archived: bool = False) -> list[dict]:
    """List all active Basecamp projects. Set include_archived=True to also fetch archived projects."""
    projects = _get("/projects.json")
    if include_archived:
        page = 1
        while True:
            chunk = _get("/projects/archived.json", page=page)
            if not chunk:
                break
            projects.extend(chunk)
            if len(chunk) < 50:
                break
            page += 1
    return projects


@mcp.tool()
def get_project(project_id: int) -> dict:
    """Get a single project with counts of its resources (todolists, topics, documents, etc)."""
    return _get(f"/projects/{project_id}.json")


@mcp.tool()
def list_todo_lists(project_id: int, completed: bool = False) -> list[dict]:
    """List to-do lists for a project. Set completed=True to get completed lists instead of active ones."""
    suffix = "/completed" if completed else ""
    return _get(f"/projects/{project_id}/todolists{suffix}.json")


@mcp.tool()
def get_todo_list(project_id: int, todo_list_id: int, exclude_todos: bool = False) -> dict:
    """Get a single to-do list with its to-dos, comments, and subscribers.

    Set exclude_todos=True for huge lists (1000+ items) — then fetch to-dos individually."""
    params = {"exclude_todos": "true"} if exclude_todos else {}
    return _get(f"/projects/{project_id}/todolists/{todo_list_id}.json", **params)


@mcp.tool()
def get_todo(project_id: int, todo_id: int) -> dict:
    """Get a single to-do item (without its comment thread — use get_message-style endpoint if needed)."""
    return _get(f"/projects/{project_id}/todos/{todo_id}.json")


@mcp.tool()
def list_topics(
    project_id: int, page: int = 1, sort: str = "newest", archived: bool = False
) -> list[dict]:
    """List topics in a project: messages, documents, calendar events, uploads, to-do lists, to-dos.

    Paginated 50/page. Filter on topicable.type == 'Message' for conversations only.
    sort: 'newest' or 'oldest'. archived=True for archived topics."""
    suffix = "/archived" if archived else ""
    return _get(f"/projects/{project_id}/topics{suffix}.json", page=page, sort=sort)


@mcp.tool()
def get_message(project_id: int, message_id: int) -> dict:
    """Get a single message (conversation) with its full comment thread and subscribers."""
    return _get(f"/projects/{project_id}/messages/{message_id}.json")


@mcp.tool()
def list_people() -> list[dict]:
    """List all people on the Basecamp account."""
    return _get("/people.json")


@mcp.tool()
def get_person(person_id: str) -> dict:
    """Get a single person by id, or pass 'me' to get the currently authenticated user."""
    return _get(f"/people/{person_id}.json")


@mcp.tool()
def find_project_by_name(query: str, limit: int = 5) -> list[dict]:
    """Fuzzy search active projects by name. Useful when you know the name but not the ID."""
    projects = _get("/projects.json")
    q = query.lower().strip()
    ranked = []
    for p in projects:
        name = (p.get("name") or "").lower()
        score = 1.0 if q in name else SequenceMatcher(None, q, name).ratio()
        ranked.append((score, p))
    ranked.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "id": p["id"],
            "name": p["name"],
            "description": p.get("description"),
            "archived": p.get("archived", False),
            "score": round(score, 3),
        }
        for score, p in ranked[:limit]
        if score > 0.3
    ]


if __name__ == "__main__":
    mcp.run()
