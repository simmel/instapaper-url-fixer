import logging

from dotenv import load_dotenv

load_dotenv()


def main() -> None:
    logging.basicConfig(level="INFO")
    logger = logging.getLogger(__name__)
