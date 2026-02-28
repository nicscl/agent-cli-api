import json
import shutil
import subprocess
from dataclasses import dataclass
from typing import Optional


class ClaudeRunError(Exception):
    pass


class ClaudeNotFoundError(ClaudeRunError):
    pass


class ClaudeTimeoutError(ClaudeRunError):
    pass


@dataclass
class ClaudeOutput:
    result: str
    total_cost_usd: float
    num_turns: int
    raw_json: dict


def find_claude(claude_bin: str = "claude") -> str:
    path = shutil.which(claude_bin)
    if not path:
        raise ClaudeNotFoundError(
            f"Claude CLI not found: '{claude_bin}'. "
            "Ensure it is installed and on PATH."
        )
    return path


def get_claude_version(claude_bin: str = "claude") -> str:
    try:
        result = subprocess.run(
            [claude_bin, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.stdout.strip()
    except Exception:
        return ""


def run_claude(
    prompt: str,
    claude_bin: str = "claude",
    model: Optional[str] = None,
    allowed_tools: Optional[list[str]] = None,
    mcp_config: Optional[str] = None,
    output_format: str = "json",
    timeout: int = 300,
) -> ClaudeOutput:
    claude_path = find_claude(claude_bin)

    cmd = [claude_path, "-p", prompt, "--output-format", output_format]

    if model:
        cmd.extend(["--model", model])

    if allowed_tools:
        cmd.extend(["--allowedTools", ",".join(allowed_tools)])

    if mcp_config:
        cmd.extend(["--mcp-config", mcp_config])

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise ClaudeTimeoutError(f"claude -p timed out after {timeout}s")
    except OSError as e:
        raise ClaudeRunError(f"Failed to execute claude: {e}")

    if result.returncode != 0:
        stderr = result.stderr.strip()[:500] if result.stderr else ""
        raise ClaudeRunError(
            f"claude -p exited with code {result.returncode}. stderr: {stderr}"
        )

    stdout = result.stdout.strip()
    if not stdout:
        raise ClaudeRunError("claude -p returned empty output")

    if output_format == "json":
        try:
            data = json.loads(stdout)
        except json.JSONDecodeError as e:
            raise ClaudeRunError(
                f"Failed to parse claude JSON output: {e}. "
                f"First 200 chars: {stdout[:200]}"
            )
        return ClaudeOutput(
            result=data.get("result", ""),
            total_cost_usd=data.get("total_cost_usd", 0.0),
            num_turns=data.get("num_turns", 0),
            raw_json=data,
        )

    return ClaudeOutput(
        result=stdout,
        total_cost_usd=0.0,
        num_turns=0,
        raw_json={},
    )
