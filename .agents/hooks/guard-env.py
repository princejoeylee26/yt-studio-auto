#!/usr/bin/env python3
"""Antigravity PreToolUse hook: block reading or exposing .env secrets while allowing runtime use."""

import json
import os
import re
import sys

ENV_FILE_RE = re.compile(r"(^|[/'\"\s])\.env(\.(?!example\b)[A-Za-z0-9._-]+)?($|['\"\s;|&><])")
DIRECT_READ_CMD_RE = re.compile(
    r"\b(cat|head|tail|less|more|bat|nl|sed|awk|grep|egrep|fgrep|rg|strings|xxd|hexdump|od|base64|pbcopy|tee|diff|tr|cut|sort|uniq)\b"
)
ENV_DUMP_RE = re.compile(
    r"(^|[;&|\n]\s*)(env\b|printenv\b|set(?=\s*($|[;&|\n]))|set\s+-[a-zA-Z]*x|set\s+-o\s+xtrace|declare\s+-[a-zA-Z]*p|typeset\s+-[a-zA-Z]*p|export\s+-[np])"
)
SECRET_VAR_PRINT_RE = re.compile(
    r"\b(echo|printf|print|console\.log)\b[^;&|\n]*\$[{]?(ELEVENLABS_API_KEY|ZERNIO_API_KEY|MINIMAX_API_KEY|FAL_KEY|REPLICATE_API_TOKEN|TELEGRAM_BOT_TOKEN|[A-Z0-9_]*(API_KEY|SECRET|TOKEN|PASSWORD))[}]?"
)
INLINE_ENV_READ_RE = re.compile(
    r"\b(python3?|node|ruby|perl|php)\b[^\n]*\.env(\.(?!example\b)[A-Za-z0-9._-]+)?\b[^\n]*\b(print|read|stdout|console\.log|puts)\b"
)


def is_protected_env_path(path: str) -> bool:
    base = os.path.basename(path.strip())
    if base == ".env":
        return True
    return base.startswith(".env.") and base != ".env.example"


def check(payload: dict) -> dict:
    tool = payload.get("toolCall") or {}
    name = (tool.get("name") or "").lower()
    args = tool.get("args") or {}

    if name in {"read_file", "view_file", "edit_file", "write_file"}:
        path = args.get("Path") or args.get("path") or ""
        if path and is_protected_env_path(path):
            return {
                "decision": "deny",
                "reason": "Blocked by guard-env-secrets: do not read or edit .env directly. Scripts may load .env at runtime without printing values.",
            }
        return {"decision": "allow"}

    if name == "run_command":
        cmd = args.get("CommandLine") or args.get("commandLine") or ""
        if ENV_DUMP_RE.search(cmd):
            return {
                "decision": "deny",
                "reason": "Blocked by guard-env-secrets: dumping shell environment variables can expose .env secrets.",
            }
        if SECRET_VAR_PRINT_RE.search(cmd):
            return {
                "decision": "deny",
                "reason": "Blocked by guard-env-secrets: printing secret env vars is forbidden. Check presence with `[ -n \"$VAR\" ] && echo set` instead.",
            }
        if ENV_FILE_RE.search(cmd) and (DIRECT_READ_CMD_RE.search(cmd) or INLINE_ENV_READ_RE.search(cmd)):
            return {
                "decision": "deny",
                "reason": "Blocked by guard-env-secrets: printing or inspecting .env contents is forbidden. Load .env inside scripts at runtime without outputting values.",
            }
        return {"decision": "allow"}

    return {"decision": "allow"}


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        # Fail closed on malformed hook input rather than silently allowing.
        print(json.dumps({"decision": "deny", "reason": "guard-env-secrets: invalid JSON input"}))
        return
    print(json.dumps(check(payload)))


if __name__ == "__main__":
    main()
