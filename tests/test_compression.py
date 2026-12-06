"""Tests for compression: pages, styles and scripts are squeezed on the way out (gzip), while
zips, fonts, pictures and the free book's files, which are squeezed already, go as they are."""
import gzip
import re

import pytest
from fastapi.testclient import TestClient

from scout.server import app

client = TestClient(app)
GZIP = {"Accept-Encoding": "gzip"}


@pytest.mark.parametrize("path", ["/", "/agents", "/agents/bill-buster", "/agents/library.css", "/agents/robots.css",
                                  "/agents/library.js", "/agents/bill-buster/SKILL.md", "/sitemap-agents.xml", "/llms.txt"])
def test_pages_styles_and_scripts_are_compressed(path):
    squeezed = client.get(path, headers=GZIP)
    assert squeezed.status_code == 200 and squeezed.headers["content-encoding"] == "gzip", path
    # What arrives, once unsqueezed, is exactly the page a browser that can't unsqueeze gets.
    plain = client.get(path, headers={"Accept-Encoding": "identity"})
    assert "content-encoding" not in plain.headers
    assert squeezed.content == plain.content


@pytest.mark.parametrize("path", ["/agents/bill-buster/download", "/agents/download-all", "/agents/download/work",
                                  "/fonts/outfit-latin-400-normal.woff2"])
def test_files_that_are_already_squeezed_go_as_they_are(path):
    reply = client.get(path, headers=GZIP)
    assert reply.status_code == 200 and "content-encoding" not in reply.headers, path


def test_the_free_book_goes_as_it_is():
    page = client.post("/book", data={"first_name": "Ada", "surname": "Lovelace", "email": "ada@example.org"})
    links = re.findall(r'href="(/book/[^"]+/(?:pdf|epub))"', page.text)
    assert len(links) == 2
    for link in links:
        reply = client.get(link, headers=GZIP)
        assert reply.status_code == 200 and "content-encoding" not in reply.headers, link


def test_a_head_request_still_gives_the_pages_length():
    """Link checkers ask "how big is this page?" with HEAD. With nothing to squeeze, the answer
    is the plain page's length."""
    head = client.head("/agents", headers=GZIP)
    assert head.status_code == 200 and head.content == b"" and "content-encoding" not in head.headers
    assert int(head.headers["content-length"]) == len(client.get("/agents").content)


def test_the_library_page_shrinks_to_well_under_its_budget():
    """The brief's budget: under 130 KB once compressed (the robots shrink to about a quarter)."""
    page = client.get("/agents").content
    assert len(gzip.compress(page, compresslevel=6)) < 130_000
