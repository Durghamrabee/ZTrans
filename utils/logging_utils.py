from __future__ import annotations

import logging

from app.config import AppConfig, ensure_user_data_dirs


def configure_logging(config: AppConfig) -> logging.Logger:
    ensure_user_data_dirs(config)
    logger = logging.getLogger("z_transform_studio")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(config.log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)
    return logger

