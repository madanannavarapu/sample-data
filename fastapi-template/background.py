"""Background task helpers.

Uses FastAPI BackgroundTasks for now.
Swap to Redis/Celery when throughput demands it.
"""

from loguru import logger


def log_background_task(task_name: str) -> None:
    logger.info("Background task executed", task=task_name)
