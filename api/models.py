from pydantic import BaseModel, Field
from typing import Optional


# ── Generic /run endpoint ────────────────────────────────────────────────────

class RunRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    model: Optional[str] = None
    allowed_tools: Optional[list[str]] = None
    mcp_config: Optional[str] = None
    timeout: Optional[int] = Field(None, ge=10, le=600)
    output_format: str = Field("json", pattern=r"^(json|text|stream-json)$")


class ClaudeResult(BaseModel):
    result: str = ""
    total_cost_usd: float = 0.0
    num_turns: int = 0


class RunResponse(BaseModel):
    success: bool
    data: Optional[ClaudeResult] = None
    error: Optional[str] = None
    duration_seconds: float = 0.0


# ── PNR /pnr/extract endpoint ───────────────────────────────────────────────

class PnrExtractRequest(BaseModel):
    extraction_ids: list[str] = Field(..., min_length=1)
    model: Optional[str] = None
    timeout: Optional[int] = Field(None, ge=30, le=600)


class PnrResult(BaseModel):
    extraction_id: str
    pnr: str


class PnrExtractResponse(BaseModel):
    success: bool
    results: list[PnrResult] = []
    raw_result: Optional[str] = None
    total_cost_usd: float = 0.0
    num_turns: int = 0
    duration_seconds: float = 0.0
    error: Optional[str] = None


# ── Health ───────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "ok"
    claude_available: bool = False
    claude_version: str = ""
