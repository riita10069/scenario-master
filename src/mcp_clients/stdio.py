"""Synchronous MCP stdio client (mcp SDK ClientSession) and the esmini_mcp binding.

The async session lives on an anyio blocking portal (event loop in a background thread), so callers
stay synchronous; one server process serves every call inside one `with` block, and calls from
several threads are multiplexed over the same session.
"""
from __future__ import annotations

import json
import os
import sys
from collections.abc import AsyncIterator
from contextlib import AbstractContextManager, asynccontextmanager
from typing import Any

from anyio.from_thread import BlockingPortal, start_blocking_portal
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from src.common.paths import ROOT
from src.mcp_clients.base import SimulatorClient

FORWARDED_ENV = ("ESMINI_BIN", "SF_OPENAI_KEY", "TMPDIR")  # TMPDIR: same temp-dir workspace root as the caller


class ToolError(RuntimeError):
    pass


class StdioMCPClient:
    """Generic: spawn `params`, initialise a session, call tools and return their JSON results."""

    def __init__(self, params: StdioServerParameters) -> None:
        self._params = params
        self._portal_cm: AbstractContextManager[BlockingPortal] | None = None
        self._portal: BlockingPortal | None = None
        self._session_cm: AbstractContextManager[ClientSession] | None = None
        self._session: ClientSession | None = None

    @asynccontextmanager
    async def _connect(self) -> AsyncIterator[ClientSession]:
        async with stdio_client(self._params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session

    def open(self) -> None:
        if self._session is not None:
            return
        self._portal_cm = start_blocking_portal()
        self._portal = self._portal_cm.__enter__()
        try:
            self._session_cm = self._portal.wrap_async_context_manager(self._connect())
            self._session = self._session_cm.__enter__()
        except BaseException:
            self._portal_cm.__exit__(*sys.exc_info())
            self._portal = self._portal_cm = None
            raise

    def close(self) -> None:
        if self._session_cm is not None:
            self._session_cm.__exit__(None, None, None)
        if self._portal_cm is not None:
            self._portal_cm.__exit__(None, None, None)
        self._session = self._session_cm = self._portal = self._portal_cm = None

    def call(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if self._session is None or self._portal is None:
            raise RuntimeError("client is not open: use it as a context manager")
        result = self._portal.call(self._session.call_tool, tool, arguments)
        text = "".join(getattr(c, "text", "") for c in result.content)
        if result.is_error:
            raise ToolError(f"{tool}: {text}")
        if isinstance(result.structured_content, dict):
            return result.structured_content
        return json.loads(text)


def esmini_server_params() -> StdioServerParameters:
    env = {k: os.environ[k] for k in FORWARDED_ENV if k in os.environ}
    return StdioServerParameters(command=sys.executable, args=["-m", "src.mcp_servers.esmini_mcp"], cwd=str(ROOT),
                                 env=env)


class EsminiClient(SimulatorClient):
    """SimulatorClient over the esmini_mcp stdio server."""

    def __init__(self, params: StdioServerParameters | None = None) -> None:
        self._mcp = StdioMCPClient(params or esmini_server_params())

    def open(self) -> None:
        self._mcp.open()

    def close(self) -> None:
        self._mcp.close()

    def run_scenario(self, xosc_path: str, out_dir: str, fixed_timestep: float = 0.05) -> dict[str, Any]:
        return self._mcp.call("run_scenario", {"xosc_path": str(xosc_path), "out_dir": str(out_dir),
                                               "fixed_timestep": fixed_timestep})

    def run_counterfactual(self, ir_json_path: str, out_dir: str,
                           intervention: str = "no_lane_change") -> dict[str, Any]:
        return self._mcp.call("run_counterfactual", {"ir_json_path": str(ir_json_path), "out_dir": str(out_dir),
                                                     "intervention": intervention})

    def extract_kpis(self, trajectory_csv: str, testcase_path: str, xodr_path: str) -> dict[str, Any]:
        return self._mcp.call("extract_kpis", {"trajectory_csv": str(trajectory_csv),
                                               "testcase_path": str(testcase_path), "xodr_path": str(xodr_path)})

    def render_birdseye(self, trajectory_csv: str, xodr_path: str, out_png: str, title: str) -> dict[str, Any]:
        return self._mcp.call("render_birdseye_png", {"trajectory_csv": str(trajectory_csv),
                                                      "xodr_path": str(xodr_path), "out_png": str(out_png),
                                                      "title": title})

    def record_video(self, xosc_path: str, out_mp4: str) -> dict[str, Any]:
        return self._mcp.call("record_video", {"xosc_path": str(xosc_path), "out_mp4": str(out_mp4)})
