import importlib.metadata as importlib_metadata
import logging
import os
import urllib.parse

import httplib2
from dotenv import load_dotenv
from instapaper import Bookmark, Instapaper  # type: ignore[import-untyped]

load_dotenv()

__metadata__ = importlib_metadata.metadata(__name__)


def main() -> None:
    logging.basicConfig(level="INFO")
    logger = logging.getLogger(__name__)

    i = Instapaper(os.getenv("INSTAPAPER_KEY"), os.getenv("INSTAPAPER_SECRET"))
    i.login(os.getenv("EMAIL_ADDRESS"), os.getenv("PASSWORD"))
    bookmarks: list[Bookmark] = []
    http = httplib2.Http(timeout=10)
    http.follow_redirects = False

    while True:
        new_bookmarks = i.bookmarks(
            limit=50 + len(bookmarks),
            have=",".join([str(a.bookmark_id) for a in bookmarks]),
        )
        if not new_bookmarks:
            break

        for b in new_bookmarks:
            logging.info("%s", b)
            if not b.html or len(b.html) < 100:
                logger.warning("%s needs archive URL", b)
                switch_to_archive_url(logger, i, http, b)
        bookmarks.extend(new_bookmarks)


def handle_url(logger: logging.Logger, url: str) -> bool:
    url_parsed = urllib.parse.urlsplit(url)
    blocked_domains = ["reddit.com", "archive.org"]
    for domain in blocked_domains:
        if url_parsed.hostname and url_parsed.hostname.endswith(domain):
            logger.info("Not handling reddit.com URLs")
            return False
    return True


def switch_to_archive_url(
    logger: logging.Logger,
    instapaper: Instapaper,
    http: httplib2.Http,
    bookmark: Bookmark,
) -> None:
    logger.info("Getting archive URL for %r", bookmark.url)
    headers = {
        "User-Agent": f"{__metadata__['Name']}/"
        f"{__metadata__['Version']} (+{__metadata__['Home-page']})"
    }

    if not handle_url(logger, bookmark.url):
        return

    archive_url = f"https://web.archive.org/web/0/{urllib.parse.quote(bookmark.url)}"
    resp, content = None, None
    try:
        resp, content = http.request(archive_url, "HEAD", headers=headers)
        if resp["status"] == "302":
            _bm = Bookmark(instapaper, {"url": resp["location"]})
            _bm.save()
            logger.info(
                "Replaced %s with %s",
                bookmark.url,
                _bm.url,  # pylint: disable=no-member
            )
            bookmark.delete()
        elif resp["status"].startswith("4"):
            logger.error(
                "Can't get archived version of %r",
                bookmark.url,
            )
        else:
            logger.error("No idea what to do, exiting: %r", resp)
            os._exit(1)
    except Exception:  # pylint: disable=broad-exception-caught
        logger.exception("%r %r", resp, content)
    # pylint: disable=line-too-long
    # HEAD https://web.archive.org/web/0/url
    # < x-archive-redirect-reason: found capture at 20141117071805
    # x-archive-redirect-reason: found capture at 20141117071805
    # < location: https://web.archive.org/web/20141117071805/https://medium.com/stanford-select/keeping-secrets-84a7697bf89f
    # location: https://web.archive.org/web/20141117071805/https://medium.com/stanford-select/keeping-secrets-84a7697bf89f
