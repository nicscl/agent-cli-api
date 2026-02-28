from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    claude_bin: str = "claude"
    default_model: str = "sonnet"
    mcp_config_path: str = ""
    default_timeout: int = 300
    max_timeout: int = 600
    pnr_prompt_template: str = ""
    pnr_allowed_tools: str = (
        "mcp__generic-extractor__get_extraction_snapshot,"
        "mcp__generic-extractor__get_node,"
        "mcp__generic-extractor__get_content,"
        "mcp__generic-extractor__list_extractions"
    )
    host: str = "0.0.0.0"
    port: int = 8000

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
