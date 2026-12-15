#!/usr/bin/env python3
"""WAVE Connect MCP server — local AI clients (Claude Desktop, Cursor, etc.)."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

from mcp.server import MCPServer

DEFAULT_ENDPOINT = (
    "https://qlfmtvlfkpzgjjnkfjjt.supabase.co/functions/v1/wave-connect"
)

ENDPOINT = os.environ.get("WAVE_ENDPOINT", DEFAULT_ENDPOINT).rstrip("/")
API_KEY = os.environ.get("WAVE_API_KEY", "").strip()

server = MCPServer(
    "wave-connect",
    version="1.0.0",
    instructions=(
        "You are connected to the user's WAVE account via WAVE Connect. "
        "Always call tools to read or change data — never invent IDs or pretend "
        "an action succeeded without a tool result. "
        "WAVE app must be open and active. "
        "Dates: ISO 8601 or DD.MM.YYYY. Time: HH:mm. "
        "Importance: low | medium | high. "
        "Use ids from read responses as goalId / taskId."
    ),
)


def _require_key() -> None:
    if not API_KEY:
        raise RuntimeError(
            "WAVE_API_KEY is not set. Add it to the MCP server env "
            "(Claude Desktop / Cursor mcp config)."
        )


def _post(payload: dict[str, Any]) -> dict[str, Any]:
    _require_key()
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        ENDPOINT,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-wave-api-key": API_KEY,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {"success": True}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(err_body) if err_body else {}
        except json.JSONDecodeError:
            parsed = {"error": err_body}
        parsed.setdefault("success", False)
        parsed["http_status"] = exc.code
        if exc.code == 403 and "APP_NOT_ACTIVE" in err_body:
            parsed["hint"] = "Open the WAVE app and keep it active, then retry."
        return parsed
    except urllib.error.URLError as exc:
        return {
            "success": False,
            "error": f"Network error: {exc.reason}",
        }


def _result(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _call(action: str, args: dict[str, Any] | None = None) -> str:
    return _result(_post({"action": action, "args": args or {}}))


# ---------------------------------------------------------------------------
# Generic
# ---------------------------------------------------------------------------


@server.tool()
def wave_call(action: str, args: dict[str, Any] | None = None) -> str:
    """Run any WAVE Connect action. Prefer specific tools when available.

    Common actions: get_goals, get_money_goals, get_tasks, get_planner_tasks,
    get_stats, create_goal, edit_goal, delete_goal, pin_goal,
    create_money_goal, edit_money_goal, delete_money_goal,
    create_task, edit_task, toggle_task_completion, delete_task,
    create_planner_task, edit_planner_task, duplicate_planner_task,
    toggle_planner_task_completion, delete_planner_task.
    """
    return _call(action, args)


@server.tool()
def wave_batch(actions: list[dict[str, Any]]) -> str:
    """Run up to 10 WAVE Connect actions in one request.

    Each item: {"action": "...", "args": {...}}.
    """
    if not actions:
        raise ValueError("actions must not be empty")
    if len(actions) > 10:
        raise ValueError("maximum 10 actions per batch")
    return _result(_post({"actions": actions}))


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------


@server.tool()
def get_goals() -> str:
    """List regular goals in WAVE."""
    return _call("get_goals")


@server.tool()
def get_money_goals() -> str:
    """List money goals in WAVE."""
    return _call("get_money_goals")


@server.tool()
def get_tasks() -> str:
    """List goal tasks in WAVE."""
    return _call("get_tasks")


@server.tool()
def get_planner_tasks() -> str:
    """List planner tasks in WAVE."""
    return _call("get_planner_tasks")


@server.tool()
def get_stats() -> str:
    """Get WAVE statistics."""
    return _call("get_stats")


# ---------------------------------------------------------------------------
# Goals
# ---------------------------------------------------------------------------


@server.tool()
def create_goal(
    name: str,
    emoji: str | None = None,
    date: str | None = None,
) -> str:
    """Create a regular goal. date: ISO 8601 or DD.MM.YYYY."""
    args: dict[str, Any] = {"name": name}
    if emoji is not None:
        args["emoji"] = emoji
    if date is not None:
        args["date"] = date
    return _call("create_goal", args)


@server.tool()
def edit_goal(
    goal_id: str,
    name: str | None = None,
    emoji: str | None = None,
    date: str | None = None,
    progress: float | None = None,
) -> str:
    """Edit a regular goal. Use goal id from get_goals."""
    args: dict[str, Any] = {"goalId": goal_id}
    if name is not None:
        args["name"] = name
    if emoji is not None:
        args["emoji"] = emoji
    if date is not None:
        args["date"] = date
    if progress is not None:
        args["progress"] = progress
    return _call("edit_goal", args)


@server.tool()
def delete_goal(goal_id: str) -> str:
    """Delete a regular goal by id from get_goals."""
    return _call("delete_goal", {"goalId": goal_id})


@server.tool()
def pin_goal(goal_id: str, pin_state: bool = True) -> str:
    """Pin or unpin a regular goal."""
    return _call("pin_goal", {"goalId": goal_id, "pinState": pin_state})


# ---------------------------------------------------------------------------
# Money goals
# ---------------------------------------------------------------------------


@server.tool()
def create_money_goal(
    target_amount: float | None = None,
    current_amount: float | None = None,
    currency: str | None = None,
    target_date: str | None = None,
) -> str:
    """Create a money goal."""
    args: dict[str, Any] = {}
    if target_amount is not None:
        args["targetAmount"] = target_amount
    if current_amount is not None:
        args["currentAmount"] = current_amount
    if currency is not None:
        args["currency"] = currency
    if target_date is not None:
        args["targetDate"] = target_date
    return _call("create_money_goal", args)


@server.tool()
def edit_money_goal(
    goal_id: str,
    target_amount: float | None = None,
    current_amount: float | None = None,
    currency: str | None = None,
    target_date: str | None = None,
    progress: float | None = None,
    pinned: bool | None = None,
) -> str:
    """Edit a money goal. Use id from get_money_goals."""
    args: dict[str, Any] = {"goalId": goal_id}
    if target_amount is not None:
        args["targetAmount"] = target_amount
    if current_amount is not None:
        args["currentAmount"] = current_amount
    if currency is not None:
        args["currency"] = currency
    if target_date is not None:
        args["targetDate"] = target_date
    if progress is not None:
        args["progress"] = progress
    if pinned is not None:
        args["pinned"] = pinned
    return _call("edit_money_goal", args)


@server.tool()
def delete_money_goal(goal_id: str) -> str:
    """Delete a money goal by id from get_money_goals."""
    return _call("delete_money_goal", {"goalId": goal_id})


# ---------------------------------------------------------------------------
# Goal tasks
# ---------------------------------------------------------------------------


@server.tool()
def create_task(
    goal_id: str,
    title: str | None = None,
    date: str | None = None,
    time: str | None = None,
    reminder_time: str | None = None,
    importance: str | None = None,
) -> str:
    """Create a task under a regular goal. importance: low|medium|high."""
    args: dict[str, Any] = {"goalId": goal_id}
    if title is not None:
        args["title"] = title
    if date is not None:
        args["date"] = date
    if time is not None:
        args["time"] = time
    if reminder_time is not None:
        args["reminderTime"] = reminder_time
    if importance is not None:
        args["importance"] = importance
    return _call("create_task", args)


@server.tool()
def edit_task(
    task_id: str,
    goal_id: str | None = None,
    title: str | None = None,
    importance: str | None = None,
    reminder_time: str | None = None,
) -> str:
    """Edit a goal task. Use ids from get_tasks."""
    args: dict[str, Any] = {"taskId": task_id}
    if goal_id is not None:
        args["goalId"] = goal_id
    if title is not None:
        args["title"] = title
    if importance is not None:
        args["importance"] = importance
    if reminder_time is not None:
        args["reminderTime"] = reminder_time
    return _call("edit_task", args)


@server.tool()
def toggle_task_completion(
    task_id: str,
    is_completed: bool,
    goal_id: str | None = None,
) -> str:
    """Mark a goal task completed or not."""
    args: dict[str, Any] = {"taskId": task_id, "isCompleted": is_completed}
    if goal_id is not None:
        args["goalId"] = goal_id
    return _call("toggle_task_completion", args)


@server.tool()
def delete_task(task_id: str, goal_id: str | None = None) -> str:
    """Delete a goal task."""
    args: dict[str, Any] = {"taskId": task_id}
    if goal_id is not None:
        args["goalId"] = goal_id
    return _call("delete_task", args)


# ---------------------------------------------------------------------------
# Planner
# ---------------------------------------------------------------------------


@server.tool()
def create_planner_task(
    title: str | None = None,
    date: str | None = None,
    time: str | None = None,
    importance: str | None = None,
) -> str:
    """Create a planner task. date: ISO or DD.MM.YYYY. time: HH:mm."""
    args: dict[str, Any] = {}
    if title is not None:
        args["title"] = title
    if date is not None:
        args["date"] = date
    if time is not None:
        args["time"] = time
    if importance is not None:
        args["importance"] = importance
    return _call("create_planner_task", args)


@server.tool()
def edit_planner_task(
    task_id: str,
    title: str | None = None,
    date: str | None = None,
    time: str | None = None,
    importance: str | None = None,
) -> str:
    """Edit a planner task. Use id from get_planner_tasks."""
    args: dict[str, Any] = {"taskId": task_id}
    if title is not None:
        args["title"] = title
    if date is not None:
        args["date"] = date
    if time is not None:
        args["time"] = time
    if importance is not None:
        args["importance"] = importance
    return _call("edit_planner_task", args)


@server.tool()
def duplicate_planner_task(task_id: str, target_date: str | None = None) -> str:
    """Duplicate a planner task, optionally to another date."""
    args: dict[str, Any] = {"taskId": task_id}
    if target_date is not None:
        args["targetDate"] = target_date
    return _call("duplicate_planner_task", args)


@server.tool()
def toggle_planner_task_completion(task_id: str, completed: bool) -> str:
    """Mark a planner task completed or not."""
    return _call(
        "toggle_planner_task_completion",
        {"taskId": task_id, "completed": completed},
    )


@server.tool()
def delete_planner_task(task_id: str) -> str:
    """Delete a planner task by id from get_planner_tasks."""
    return _call("delete_planner_task", {"taskId": task_id})


def main() -> None:
    if not API_KEY:
        print(
            "WARNING: WAVE_API_KEY is empty — tools will fail until it is set.",
            file=sys.stderr,
        )
    server.run()


if __name__ == "__main__":
    main()
