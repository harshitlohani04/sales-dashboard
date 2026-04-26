from __future__ import annotations

import logging
from pathlib import Path


def get_pipeline_logger(
    name: str = "sales_predictor",
    log_file: str | Path | None = None,
    level: int = logging.INFO,
) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if not any(isinstance(handler, logging.StreamHandler) for handler in logger.handlers):
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    if log_file is not None:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        resolved_log_path = str(log_path.resolve())
        file_exists = any(
            isinstance(handler, logging.FileHandler)
            and getattr(handler, "baseFilename", None) == resolved_log_path
            for handler in logger.handlers
        )
        if not file_exists:
            file_handler = logging.FileHandler(log_path, encoding="utf-8")
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

    return logger


def log_step(logger: logging.Logger | None, step: str, **details) -> None:
    if logger is None:
        return
    if details:
        detail_text = ", ".join(f"{key}={value}" for key, value in details.items())
        logger.info("%s | %s", step, detail_text)
        return
    logger.info("%s", step)

