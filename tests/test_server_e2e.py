"""End-to-end test: spawn the real server over stdio and talk MCP to it,
backed by the fake adb executable."""

import asyncio
import json
import os
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

EXPECTED_TOOLS = {
    "list_devices",
    "get_device_info",
    "screenshot",
    "dump_ui_tree",
    "tap",
    "swipe",
    "press_key",
    "input_text",
    "launch_app",
    "list_packages",
    "install_apk",
    "uninstall_package",
    "logcat",
    "shell_readonly",
}

SRC = os.path.join(os.path.dirname(__file__), "..", "src")


def _text(result) -> str:
    return "".join(c.text for c in result.content if c.type == "text")


async def _run(fake_adb: str):
    env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONPATH": os.path.abspath(SRC),
        "ADB_PATH": fake_adb,
    }
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "adb_device_mcp"], env=env
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            names = [t.name for t in tools.tools]
            # Exact match, not a subset: a newly added tool must be
            # listed here (and given expected hints below) or this
            # fails — otherwise it could ship without annotations.
            assert len(names) == len(set(names)), "duplicate tool names"
            assert len(names) == len(EXPECTED_TOOLS)
            assert set(names) == EXPECTED_TOOLS

            # Every tool carries explicit annotation hints with real
            # booleans, so clients/catalogs never fall back to the
            # risky schema defaults (non-read-only, destructive,
            # non-idempotent, open-world).
            expected_hints = {
                # name: (readOnly, destructive, idempotent, openWorld)
                "list_devices": (True, False, True, False),
                "get_device_info": (True, False, True, False),
                "screenshot": (True, False, True, False),
                "dump_ui_tree": (True, False, True, False),
                "tap": (False, True, False, True),
                "swipe": (False, True, False, True),
                "press_key": (False, True, False, True),
                "input_text": (False, False, False, True),
                "launch_app": (False, False, True, True),
                "list_packages": (True, False, True, False),
                "install_apk": (False, True, True, False),
                "uninstall_package": (False, True, True, False),
                "logcat": (True, False, True, False),
                "shell_readonly": (True, False, True, False),
            }
            assert set(expected_hints) == EXPECTED_TOOLS
            by_name = {t.name: t for t in tools.tools}
            assert len(by_name) == len(tools.tools), "duplicate tool names"
            for name, expected in expected_hints.items():
                ann = by_name[name].annotations
                assert ann is not None, f"{name} missing annotations"
                actual = (
                    ann.readOnlyHint,
                    ann.destructiveHint,
                    ann.idempotentHint,
                    ann.openWorldHint,
                )
                assert all(isinstance(v, bool) for v in actual), name
                assert actual == expected, name

            result = await session.call_tool("list_devices", {})
            assert not result.isError
            payload = json.loads(_text(result))
            assert payload["error"] is None
            serials = [d["serial"] for d in payload["devices"]]
            assert serials == ["emulator-5554", "R5CR30ABCDE"]

            result = await session.call_tool("get_device_info", {})
            assert not result.isError
            info = json.loads(_text(result))
            assert info["model"] == "Pixel 8"
            assert info["battery_level"] == "87"

            result = await session.call_tool(
                "shell_readonly", {"command": "getprop ro.product.model"}
            )
            assert not result.isError
            assert "Pixel 8" in _text(result)

            result = await session.call_tool(
                "shell_readonly", {"command": "rm -rf /"}
            )
            assert result.isError

            result = await session.call_tool("dump_ui_tree", {})
            assert not result.isError
            tree = _text(result)
            assert "Button" in tree and "[clickable]" in tree

            result = await session.call_tool("screenshot", {})
            assert not result.isError
            assert any(c.type == "image" for c in result.content)

            result = await session.call_tool("tap", {"x": 10, "y": 20})
            assert not result.isError

            result = await session.call_tool("press_key", {"key": "HOME"})
            assert not result.isError

            result = await session.call_tool("press_key", {"key": "NOPE"})
            assert result.isError


def test_server_end_to_end(fake_adb):
    asyncio.run(_run(fake_adb))
