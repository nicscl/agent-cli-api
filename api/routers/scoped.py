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
from api.scopes import list_scopes, load_scope

router = APIRouter(prefix="/s")


@router.get("/", summary="List available scopes")
def get_scopes():
    return {"scopes": list_scopes()}


@router.post("/{scope}/run", response_model=RunResponse)
def scoped_run(
    scope: str,
    req: RunRequest,
    settings: Settings = Depends(get_settings),
):
    try:
        s = load_scope(scope)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Unknown scope: {scope}")

    model = req.model or s.default_model
    timeout = min(req.timeout or settings.default_timeout, s.max_timeout)

    start = time.time()
    try:
        output = run_claude(
            prompt=req.prompt,
            claude_bin=settings.claude_bin,
            model=model,
            allowed_tools=s.allowed_tools,
            mcp_config=s.mcp_config_path,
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
