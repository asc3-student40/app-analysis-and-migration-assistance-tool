from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_LOG_DIR = _PROJECT_ROOT / "logs"
_MAX_LOG_FILES = 5
_LOGGER_NAME = "app.runtime"

_logger: logging.Logger | None = None
_log_file_path: Path | None = None


def _purge_old_logs(max_files: int = _MAX_LOG_FILES) -> None:
    if not _LOG_DIR.exists():
        return

    files = sorted(
        _LOG_DIR.glob("app_run_*.log"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for stale in files[max_files:]:
        try:
            stale.unlink()
        except OSError:
            continue


def init_runtime_logging() -> Path:
    global _logger, _log_file_path

    _LOG_DIR.mkdir(parents=True, exist_ok=True)
    _purge_old_logs(max_files=_MAX_LOG_FILES - 1)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    _log_file_path = _LOG_DIR / f"app_run_{timestamp}.log"

    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    file_handler = logging.FileHandler(_log_file_path, encoding="utf-8")
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    _logger = logger
    log_runtime_message("[app-lifecycle] startup")

    _purge_old_logs(max_files=_MAX_LOG_FILES)
    return _log_file_path


def log_runtime_message(message: str) -> None:
    if _logger is not None:
        _logger.info(message)


def shutdown_runtime_logging() -> None:
    global _logger

    if _logger is None:
        return

    log_runtime_message("[app-lifecycle] shutdown")
    for handler in list(_logger.handlers):
        _logger.removeHandler(handler)
        handler.close()
    _logger = None


def get_current_log_file() -> str | None:
    if _log_file_path is None:
        return None
    return str(_log_file_path)


def log_llm_key_usage_start(*, stage: str, model: str, configured_model: str | None = None) -> None:
    """Log the beginning of an OpenAI credential-scoped model invocation."""
    configured = configured_model or "<unset>"
    log_runtime_message(
        f"[llm-usage] stage={stage} provider=openai credential=OPENAI_API_KEY status=engaged "
        f"model_in_use='{model}' configured_ai_model='{configured}'"
    )


def log_llm_key_usage_end(*, stage: str, model: str) -> None:
    """Log completion of an OpenAI credential-scoped model invocation."""
    log_runtime_message(
        f"[llm-usage] stage={stage} provider=openai credential=OPENAI_API_KEY status=completed "
        f"message='OpenAI credential usage completed for this model invocation.' model_in_use='{model}'"
    )
