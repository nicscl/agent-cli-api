import logging
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

from api.config import get_settings
from api.routers import health, pnr, run, scoped

# Load .env from project root
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    # Auto-resolve PNR prompt template path if not set
    if not settings.pnr_prompt_template:
        default = Path.home() / "projects" / "bulk-ai-tools" / "checkers" / "pnr_claude_prompt.md"
        if default.exists():
            settings.pnr_prompt_template = str(default)
        else:
            logger = logging.getLogger("api")
            logger.warning("PNR_PROMPT_TEMPLATE not set and default not found at %s", default)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
    )
    logger = logging.getLogger("api")
    logger.info("Claude bin: %s", settings.claude_bin)
    logger.info("Default model: %s", settings.default_model)
    logger.info("MCP config: %s", settings.mcp_config_path or "(not set)")
    logger.info("PNR template: %s", settings.pnr_prompt_template)
    logger.info("Timeout: %ds (max %ds)", settings.default_timeout, settings.max_timeout)

    yield


app = FastAPI(
    title="Claude CLI API",
    description="HTTP wrapper around claude -p CLI calls",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(run.router)
app.include_router(pnr.router)
app.include_router(scoped.router)


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run("api.main:app", host=settings.host, port=settings.port)
