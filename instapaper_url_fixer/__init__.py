import logging
import os

from dotenv import load_dotenv
from instapaper import Bookmark, Instapaper  # type: ignore[import-untyped]

load_dotenv()


def main() -> None:
    logging.basicConfig(level="INFO")
    logger = logging.getLogger(__name__)

    i = Instapaper(os.getenv("INSTAPAPER_KEY"), os.getenv("INSTAPAPER_SECRET"))
    i.login(os.getenv("EMAIL_ADDRESS"), os.getenv("PASSWORD"))
    bookmarks: list[Bookmark] = []

    while True:
        new_bookmarks = i.bookmarks(
            limit=5 + len(bookmarks),
            have=",".join([str(a.bookmark_id) for a in bookmarks]),
        )
        if not new_bookmarks:
            break
