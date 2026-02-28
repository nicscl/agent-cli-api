from fastapi import APIRouter, Depends

from api.config import Settings, get_settings
from api.claude_runner import find_claude, get_claude_version, ClaudeNotFoundError
from api.models import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(settings: Settings = Depends(get_settings)):
    claude_available = False
    claude_version = ""
    try:
        find_claude(settings.claude_bin)
        claude_available = True
        claude_version = get_claude_version(settings.claude_bin)
    except ClaudeNotFoundError:
        pass

    return HealthResponse(
        status="ok",
        claude_available=claude_available,
        claude_version=claude_version,
    )
