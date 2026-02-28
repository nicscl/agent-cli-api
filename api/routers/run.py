import time

from fastapi import APIRouter, Depends, HTTPException

from api.config import Settings, get_settings
from api.claude_runner import (
    ClaudeNotFoundError,
    ClaudeRunError,
    ClaudeTimeoutError,
    run_claude,
)
from api.models import ClaudeResult, RunRequest, RunResponse

router = APIRouter()


@router.post("/run", response_model=RunResponse)
def run_prompt(req: RunRequest, settings: Settings = Depends(get_settings)):
    model = req.model or settings.default_model
    timeout = min(req.timeout or settings.default_timeout, settings.max_timeout)
    mcp_config = req.mcp_config or settings.mcp_config_path or None

    start = time.time()
    try:
        output = run_claude(
            prompt=req.prompt,
            claude_bin=settings.claude_bin,
            model=model,
            allowed_tools=req.allowed_tools,
            mcp_config=mcp_config,
            output_format=req.output_format,
            timeout=timeout,
        )
    except ClaudeNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ClaudeTimeoutError as e:
        raise HTTPException(status_code=504, detail=str(e))
    except ClaudeRunError as e:
        return RunResponse(
            success=False,
            error=str(e),
            duration_seconds=time.time() - start,
        )

    return RunResponse(
        success=True,
        data=ClaudeResult(
            result=output.result,
            total_cost_usd=output.total_cost_usd,
            num_turns=output.num_turns,
        ),
        duration_seconds=time.time() - start,
    )
