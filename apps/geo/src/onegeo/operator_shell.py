"""An optional command router over the same one-shot operations."""

import re
import shlex
import sys

from boundary_policy import SourceBlocked
from storage import Busy, InvalidData, safe_id
from terminal import emit, safe_display


COMMANDS = {"help", "use", "doctor", "plan", "run", "status", "resume", "inspect", "review", "survey", "benchmark",
            "export", "exit"}


def route(line, scope):
    if len(line) > 1000 or re.search(r"[\x00-\x1f\x7f]", line):
        raise InvalidData("Enter one bounded command.")
    parts = [item[1:-1] if item.startswith(("'", '"')) and item.endswith(item[0]) else item
             for item in shlex.split(line, posix=False)]
    if not parts or not parts[0].startswith("/") or parts[0][1:] not in COMMANDS:
        raise InvalidData("Use /help to list OneGeo commands.")
    command, values = parts[0][1:], parts[1:]
    if command == "use":
        if len(values) != 2:
            raise InvalidData("Use /use ULB WARD.")
        return command, tuple(safe_id(value) for value in values)
    if command in {"help", "exit"}:
        if values:
            raise InvalidData("This shell command takes no arguments.")
        return command, []
    if any(value.split("=", 1)[0] in {"--root", "--workspace", "--config"} for value in values):
        raise InvalidData("The shell uses the workspace and configuration selected at startup.")
    if command in {"plan", "run", "review", "survey"}:
        if any(value.split("=", 1)[0] in {"--ulb", "--ward"} for value in values):
            raise InvalidData("Use /use to change ward scope.")
        values.extend(["--ulb", scope[0], "--ward", scope[1]])
    return command, values


def shell(args, cli, run):
    if args.non_interactive:
        raise InvalidData("Use the one-shot grammar in scheduled or non-interactive mode.")
    scope = safe_id(args.ulb), safe_id(args.ward)
    base = ["--root", str(args.root), "--config", str(args.config)]
    if args.offline:
        base.append("--offline")
    if sys.stdin.isatty():
        print("OneGeo shell. Use /help. Commands are kept in this session only.", file=sys.stderr)
    while True:
        if sys.stdin.isatty():
            print(f"geo[{scope[0]}/{scope[1]}]> ", end="", file=sys.stderr, flush=True)
        line = sys.stdin.readline(1002)
        if not line:
            break
        try:
            command, values = route(line.rstrip("\r\n"), scope)
            if command == "exit":
                break
            if command == "help":
                emit({"commands": ["/" + name for name in sorted(COMMANDS)], "scope": list(scope)}, args.display_format)
            elif command == "use":
                scope = values
                emit({"outcome": "SCOPE_SELECTED", "scope": list(scope)}, args.display_format)
            else:
                code, result = run(cli([*base, command, *values]))
                emit({"exit_code": code, **result}, args.display_format)
        except (InvalidData, SourceBlocked, Busy, OSError, ValueError) as error:
            emit({"outcome": "COMMAND_REJECTED", "reason": safe_display(error)}, args.display_format)
    return 0, {"outcome": "SHELL_CLOSED", "scope": list(scope)}
