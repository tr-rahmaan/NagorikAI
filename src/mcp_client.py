"""
NagorikAI Model Context Protocol (MCP) Client Bridge.
Connects to NagorikAI's MCP Server (or any compatible MCP server) over stdio
JSON-RPC 2.0 using the official `mcp` Python SDK (`ClientSession` + `stdio_client`).
"""

import asyncio
import concurrent.futures
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_SRC_DIR)
if _BASE_DIR not in sys.path:
    sys.path.insert(0, _BASE_DIR)

from src.telemetry import TelemetryTracker

DEFAULT_SERVER_SCRIPT = os.path.join(_SRC_DIR, "mcp_server.py")
TELEMETRY_PATH = os.path.join(_BASE_DIR, "scratch", "telemetry.json")


class MCPClientBridge:
    """Client interface for discovering endpoints and invoking tools over MCP stdio."""

    def __init__(
        self,
        server_script: str = DEFAULT_SERVER_SCRIPT,
        telemetry_path: str = TELEMETRY_PATH,
    ):
        self.server_script = server_script
        self.telemetry_path = telemetry_path

    def _server_params(self) -> StdioServerParameters:
        env = os.environ.copy()
        env["PYTHONPATH"] = _BASE_DIR
        return StdioServerParameters(
            command=sys.executable,
            args=[self.server_script, "--transport", "stdio"],
            env=env,
        )

    async def inspect_server(self) -> Dict[str, Any]:
        """Performs a live MCP handshake and enumerates tools, resources, and prompts."""
        t0 = time.perf_counter()
        async with stdio_client(self._server_params()) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                init_res = await session.initialize()
                tools_res = await session.list_tools()
                resources_res = await session.list_resources()
                templates_res = await session.list_resource_templates()
                prompts_res = await session.list_prompts()

        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        server_info = getattr(init_res, "serverInfo", None)
        tools = [
            {
                "name": t.name,
                "description": (t.description or "").strip(),
            }
            for t in tools_res.tools
        ]
        resources = [str(r.uri) for r in resources_res.resources]
        templates = [str(rt.uriTemplate) for rt in templates_res.resourceTemplates]
        prompts = [p.name for p in prompts_res.prompts]

        TelemetryTracker(self.telemetry_path).record_event(
            "mcp_handshake",
            module="mcp",
            metadata={
                "server": getattr(server_info, "name", "nagorik-ai"),
                "tools": len(tools),
                "latency_ms": latency_ms,
            },
        )

        return {
            "status": "connected",
            "transport": "stdio",
            "protocol_version": getattr(init_res, "protocolVersion", ""),
            "server_name": getattr(server_info, "name", "nagorik-ai"),
            "server_version": getattr(server_info, "version", ""),
            "latency_ms": latency_ms,
            "tools": tools,
            "resources": resources,
            "resource_templates": templates,
            "prompts": prompts,
            "total_endpoints": len(tools) + len(resources) + len(templates) + len(prompts),
        }

    async def call_tool(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Invokes a tool on the MCP server over stdio JSON-RPC 2.0."""
        t0 = time.perf_counter()
        args = arguments or {}
        async with stdio_client(self._server_params()) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments=args)

        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        text_parts: List[str] = []
        for item in getattr(result, "content", []) or []:
            txt = getattr(item, "text", None)
            if txt:
                text_parts.append(txt)

        parsed_payload: Any = None
        joined = "\n".join(text_parts)
        if joined:
            try:
                parsed_payload = json.loads(joined)
            except Exception:
                parsed_payload = joined

        TelemetryTracker(self.telemetry_path).record_event(
            "mcp_tool_call",
            module="mcp",
            metadata={"tool": tool_name, "latency_ms": latency_ms},
        )

        return {
            "tool": tool_name,
            "is_error": bool(getattr(result, "isError", False)),
            "latency_ms": latency_ms,
            "result": parsed_payload,
            "raw_text": joined,
        }

    async def read_resource(self, uri: str) -> Dict[str, Any]:
        """Reads an MCP resource URI over stdio JSON-RPC 2.0."""
        t0 = time.perf_counter()
        async with stdio_client(self._server_params()) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.read_resource(uri)

        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        contents: List[str] = []
        for item in getattr(result, "contents", []) or []:
            txt = getattr(item, "text", None)
            if txt:
                contents.append(txt)

        return {
            "uri": uri,
            "latency_ms": latency_ms,
            "content": "\n".join(contents),
        }

    @staticmethod
    def _run_sync(coro: Any) -> Any:
        """Runs an async MCP coroutine safely even inside active UI event loops."""
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result(timeout=20)

    def inspect_server_sync(self) -> Dict[str, Any]:
        return self._run_sync(self.inspect_server())

    def call_tool_sync(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self._run_sync(self.call_tool(tool_name, arguments=arguments))

    def read_resource_sync(self, uri: str) -> Dict[str, Any]:
        return self._run_sync(self.read_resource(uri))
