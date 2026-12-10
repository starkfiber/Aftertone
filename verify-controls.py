#!/usr/bin/env python3
"""Exercise the CLI and MCP views of the same recording catalog."""
import json
import subprocess
import sys

app = sys.argv[1]
catalog = json.loads(subprocess.check_output([app, "list"], timeout=5))
assert catalog["directory"].endswith("/Music/Aftertone")
assert all(name.endswith(".caf") and not name.endswith(".partial.caf")
           for name in catalog["recordings"])

def request(method, ident=None, params=None):
    message = {"jsonrpc": "2.0", "method": method}
    if ident is not None:
        message["id"] = ident
    if params is not None:
        message["params"] = params
    return json.dumps(message).encode()

requests = [
    request("tools/list", "before"),
    request("initialize", 1, {"protocolVersion": "2025-11-25",
                             "clientInfo": {"name": "local-smoke", "version": "1"},
                             "capabilities": {}}),
    request("notifications/initialized"),
    request("tools/list", 2),
    request("tools/call", 3, {"name": "list_recordings", "arguments": {}}),
    request("tools/call", 4, {"name": "list_recordings", "arguments": {"path": "/tmp"}}),
    request("unknown", 5),
    b"{ invalid json",
    request("ping", 6),
]
reply = subprocess.run([app, "mcp"], input=b"\n".join(requests) + b"\n",
                       capture_output=True, check=True, timeout=5)
assert not reply.stderr
responses = [json.loads(line) for line in reply.stdout.splitlines()]
assert len(responses) == 8
before, init, tools, listed, invalid, unknown, bad_json, ping = responses
assert before["error"]["code"] == -32002
assert init["result"]["protocolVersion"] == "2025-11-25"
assert tools["result"]["tools"][0]["name"] == "list_recordings"
assert listed["result"]["structuredContent"] == catalog
assert json.loads(listed["result"]["content"][0]["text"]) == catalog
assert invalid["error"]["code"] == -32602
assert unknown["error"]["code"] == -32601
assert bad_json["error"]["code"] == -32700 and bad_json["id"] is None
assert ping["result"] == {}
oversized = subprocess.run([app, "mcp"], input=b" " * 8193 + b"\n",
                           capture_output=True, timeout=5)
assert oversized.returncode == 1 and not oversized.stdout
print("CLI and MCP catalog agree. Handshake, discovery, errors, and input bound passed.")

discovery = b"\n".join(requests[1:4]) + b"\n"
controlled = subprocess.check_output([app, "mcp", "--control"], input=discovery, timeout=5)
names = {tool["name"] for tool in json.loads(controlled.splitlines()[-1])["result"]["tools"]}
assert names == {"list_recordings", "status", "start", "mark", "stop"}
assert len(tools["result"]["tools"]) == 1
print("Opt-in MCP session exposes all five commands.")
