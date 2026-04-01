import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

SCOPES_DIR = Path(__file__).resolve().parent.parent / "scopes"
GENERATED_DIR = SCOPES_DIR / ".generated"


@dataclass
class Scope:
    name: str
    mcp_config_path: str
    allowed_tools: list[str] = field(default_factory=list)
    default_model: str = "sonnet"
    max_timeout: int = 300


_cache: dict[str, Scope] = {}


def load_scope(name: str) -> Scope:
    if name in _cache:
        return _cache[name]

    scope_file = SCOPES_DIR / f"{name}.json"
    if not scope_file.exists():
        raise ValueError(f"Unknown scope: {name}")

    with open(scope_file) as f:
        data = json.load(f)

    # Write the MCP config portion to a generated file for claude CLI
    GENERATED_DIR.mkdir(exist_ok=True)
    mcp_path = GENERATED_DIR / f"{name}.mcp.json"
    with open(mcp_path, "w") as f:
        json.dump({"mcpServers": data["mcp_servers"]}, f, indent=2)

    scope = Scope(
        name=name,
        mcp_config_path=str(mcp_path),
        allowed_tools=data.get("allowed_tools", []),
        default_model=data.get("default_model", "sonnet"),
        max_timeout=data.get("max_timeout", 300),
    )
    _cache[name] = scope
    logger.info("Loaded scope '%s' with %d tools", name, len(scope.allowed_tools))
    return scope


def list_scopes() -> list[str]:
    return sorted(f.stem for f in SCOPES_DIR.glob("*.json"))
