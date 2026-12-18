import os
import sys
from pathlib import Path
from urllib.parse import parse_qs


TEMPLATE_PATH = Path(__file__).parent / "templates" / "base.html"


def render_page(content):
    """Loads the common HTML template and inserts the page content."""
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    return template.replace("{content}", content)


def get_post_data():
    """Reads data submitted through an HTML POST form."""
    content_length = int(os.environ.get("CONTENT_LENGTH", 0))
    body = sys.stdin.read(content_length)
    return parse_qs(body)
