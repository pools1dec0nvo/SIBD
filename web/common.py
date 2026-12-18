import os
import sys
from math import ceil
from pathlib import Path
from urllib.parse import parse_qs


PAGE_SIZE = 10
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


def get_page(total_rows):
    """
    Reads the requested page from the query string.
    Returns the (valid) page number and the row offset of that page.
    """
    query = parse_qs(os.environ.get("QUERY_STRING", ""))

    try:
        page = int(query.get("page", ["1"])[0])
    except ValueError:
        page = 1

    page = min(max(page, 1), page_count(total_rows))

    return page, (page - 1) * PAGE_SIZE


def page_count(total_rows):
    """Number of pages needed to list total_rows rows (at least one)."""
    return max(1, ceil(total_rows / PAGE_SIZE))


def pager(page, total_rows):
    """Builds the Previous / Next links for a paginated list."""
    last_page = page_count(total_rows)

    if last_page == 1:
        return ""

    previous_link = (
        f'<a href="?page={page - 1}">&laquo; Previous</a>'
        if page > 1 else '<span class="disabled">&laquo; Previous</span>'
    )
    next_link = (
        f'<a href="?page={page + 1}">Next &raquo;</a>'
        if page < last_page else '<span class="disabled">Next &raquo;</span>'
    )

    return f"""
    <nav class="pager">
        {previous_link}
        <span>Page {page} of {last_page}</span>
        {next_link}
    </nav>
    """
