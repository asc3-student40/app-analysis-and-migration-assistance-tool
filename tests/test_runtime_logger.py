from pathlib import Path

from app.logging import runtime_logger


def test_runtime_logger_creates_file_and_purges_to_max_five(tmp_path) -> None:
    original_log_dir = runtime_logger._LOG_DIR

    try:
        runtime_logger._LOG_DIR = tmp_path

        for i in range(6):
            old_file = tmp_path / f"app_run_20000101_00000{i}.log"
            old_file.write_text("old", encoding="utf-8")

        log_path = runtime_logger.init_runtime_logging()
        runtime_logger.log_runtime_message("hello")
        runtime_logger.shutdown_runtime_logging()

        files = sorted(tmp_path.glob("app_run_*.log"))
        assert len(files) == 5
        assert log_path.exists()
        text = log_path.read_text(encoding="utf-8")
        assert "[app-lifecycle] startup" in text
        assert "hello" in text
        assert "[app-lifecycle] shutdown" in text
    finally:
        runtime_logger._LOG_DIR = original_log_dir
