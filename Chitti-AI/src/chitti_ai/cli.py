import argparse
import logging

import uvicorn

from chitti_ai.core.config import Settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Chitti AI local backend")
    parser.add_argument("command", choices=["serve"], nargs="?", default="serve")
    parser.parse_args()
    settings = Settings()
    logging.basicConfig(level=settings.log_level)
    uvicorn.run(
        "chitti_ai.app:create_app",
        factory=True,
        host=settings.app_host,
        port=settings.app_port,
        workers=1,
        log_level=settings.log_level.lower(),
    )
