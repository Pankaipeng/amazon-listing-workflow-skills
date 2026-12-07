#!/usr/bin/env python3
"""Call SellerSprite MCP V2 with the documented wire names (for example asin.detail)."""

import itertools
import json
import os
import sys
import urllib.error
import urllib.request

URL = "https://mcp.sellersprite.com/v2/mcp"


class SellerSpriteClient:
    def __init__(self, secret_key):
        self.secret_key = secret_key
        self.session_id = None
        self.protocol = None
        self.ids = itertools.count(1)

    def rpc(self, method, params=None, notification=False):
        body = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body["params"] = params
        if not notification:
            body["id"] = next(self.ids)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "secret-key": self.secret_key,
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
            headers["MCP-Protocol-Version"] = self.protocol
        request = urllib.request.Request(
            URL, data=json.dumps(body).encode("utf-8"), headers=headers
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            if method == "initialize":
                self.session_id = response.headers.get("Mcp-Session-Id")
            if notification:
                return None
            content_type = response.headers.get("Content-Type", "")
            if "text/event-stream" in content_type:
                lines = []
                for raw_line in response:
                    line = raw_line.decode("utf-8").rstrip("\r\n")
                    if line.startswith("data:"):
                        lines.append(line[5:].lstrip())
                    elif not line and lines:
                        message = json.loads("\n".join(lines))
                        if message.get("id") == body["id"]:
                            break
                        lines.clear()
                else:
                    raise ValueError("MCP stream ended before the response")
            else:
                message = json.load(response)
        if not isinstance(message, dict) or message.get("id") != body["id"]:
            raise ValueError("Unexpected MCP response ID")
        if "error" in message:
            raise ValueError(message["error"])
        return message["result"]

    def initialize(self):
        self.session_id = None
        self.protocol = None
        result = self.rpc("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "amazon-listing-workflow-skills", "version": "2.0"},
        })
        self.protocol = result["protocolVersion"]
        self.rpc("notifications/initialized", notification=True)

    def call(self, name, arguments):
        if not self.protocol:
            self.initialize()
        result = self.rpc("tools/call", {"name": name, "arguments": arguments})
        payload = result.get("structuredContent")
        if payload is None:
            for block in result.get("content", []):
                if block.get("type") == "text":
                    raw = block.get("text", "")
                    try:
                        payload = json.loads(raw)
                    except ValueError:
                        payload = {"text": raw}
                    break
        if not isinstance(payload, dict):
            raise ValueError("MCP tool response lacks an object payload")
        billing = payload.get("billing") or {}
        if billing.get("chargedUnits") is not None:
            message = f"卖家精灵本次扣 {billing['chargedUnits']} 次"
            if billing.get("remainingUnits") is not None:
                message += f"，剩余 {billing['remainingUnits']} 次"
            print(message, file=sys.stderr)
        return {"error": payload} if result.get("isError") else payload


_client = None


def call_tool(name, arguments):
    global _client
    key = os.environ.get("SELLERSPRITE_API_KEY") or os.environ.get("SELLERSPRITE_SECRET_KEY")
    if not key:
        return {"error": "Set SELLERSPRITE_API_KEY or SELLERSPRITE_SECRET_KEY"}
    if _client is None or _client.secret_key != key:
        _client = SellerSpriteClient(key)
    try:
        return _client.call(name, arguments)
    except (OSError, ValueError, KeyError, TypeError) as error:
        _client = None
        return {"error": str(error)}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        raise SystemExit('Usage: mcp_call.py <v2.tool.name> [JSON arguments]')
    payload = call_tool(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1 if "error" in payload else 0)
