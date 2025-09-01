import logging
import re
import time
from typing import Optional
from bs4 import BeautifulSoup
import requests

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

# NOTE: Enrichment is opt-in. Scraping can be fragile and must respect TOS.

def extract_code_length_from_html(html: str) -> Optional[int]:
    try:
        soup = BeautifulSoup(html, "html.parser")
        # common LeetCode patterns
        ta = soup.find("textarea", {"id": "submissionCode"})
        if ta and ta.text:
            return len(ta.text)
        pre = soup.find("pre")
        if pre and pre.text:
            return len(pre.text)
        # fallback regex for JS-embedded code variable
        m = re.search(r'(?s)var\s+code\s*=\s*`(.+?)`;', html)
        if m:
            return len(m.group(1))
    except Exception:
        logger.exception("Failed to parse HTML for code length")
    return None


def fetch_submission_code_length(session: requests.Session, submission_url: str, delay: float = 1.0, max_retries: int = 3) -> Optional[int]:
    for attempt in range(max_retries):
        try:
            time.sleep(delay)
            resp = session.get(submission_url, timeout=20)
            resp.raise_for_status()
            return extract_code_length_from_html(resp.text)
        except Exception as e:
            logger.warning("Enrichment fetch attempt %d failed for %s: %s", attempt+1, submission_url, e)
            time.sleep(0.5 * (2 ** attempt))
    return None