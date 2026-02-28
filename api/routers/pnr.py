import time
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from api.config import Settings, get_settings
from api.claude_runner import (
    ClaudeNotFoundError,
    ClaudeRunError,
    ClaudeTimeoutError,
    run_claude,
)
from api.models import PnrExtractRequest, PnrExtractResponse, PnrResult

router = APIRouter(prefix="/pnr", tags=["pnr"])


def load_prompt_template(path: str) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"PNR prompt template not found: {path}")
    return p.read_text(encoding="utf-8")


def build_pnr_prompt(template: str, extraction_ids: list[str]) -> str:
    id_list = "\n".join(f"- {eid}" for eid in extraction_ids)
    return template.replace("{{EXTRACTION_IDS}}", id_list)


def parse_pnr_csv(text: str, expected_ids: list[str]) -> list[PnrResult]:
    results_map: dict[str, str] = {}
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or not line.startswith("ext_"):
            continue
        parts = line.split(",", 1)
        ext_id = parts[0].strip()
        pnr = parts[1].strip() if len(parts) > 1 else ""
        results_map[ext_id] = pnr

    return [
        PnrResult(extraction_id=eid, pnr=results_map.get(eid, ""))
        for eid in expected_ids
    ]


@router.post("/extract", response_model=PnrExtractResponse)
def pnr_extract(req: PnrExtractRequest, settings: Settings = Depends(get_settings)):
    if not settings.mcp_config_path:
        raise HTTPException(
            status_code=500,
            detail="MCP_CONFIG_PATH not configured. Set it in .env or environment.",
        )

    try:
        template = load_prompt_template(settings.pnr_prompt_template)
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))

    prompt = build_pnr_prompt(template, req.extraction_ids)
    model = req.model or settings.default_model
    timeout = min(req.timeout or settings.default_timeout, settings.max_timeout)
    allowed_tools = [t for t in settings.pnr_allowed_tools.split(",") if t]

    start = time.time()
    try:
        output = run_claude(
            prompt=prompt,
            claude_bin=settings.claude_bin,
            model=model,
            allowed_tools=allowed_tools,
            mcp_config=settings.mcp_config_path,
            output_format="json",
            timeout=timeout,
        )
    except ClaudeNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ClaudeTimeoutError as e:
        raise HTTPException(status_code=504, detail=str(e))
    except ClaudeRunError as e:
        return PnrExtractResponse(
            success=False,
            error=str(e),
            duration_seconds=time.time() - start,
        )

    elapsed = time.time() - start
    results = parse_pnr_csv(output.result, req.extraction_ids)

    return PnrExtractResponse(
        success=True,
        results=results,
        raw_result=output.result,
        total_cost_usd=output.total_cost_usd,
        num_turns=output.num_turns,
        duration_seconds=elapsed,
    )
