"""MkDocs hooks for the handbook site (loaded via ``hooks:`` in mkdocs.yml).

The sidebar labels in mkdocs.yml are deliberately short ("Material",
"Exercises"), because they sit under a section that already names the session.
MkDocs also uses that label as the page title, so without this hook the browser
tab and the link-preview card for every session would just say "Material".

This hook gives each page a proper title, taken from its first top-level
heading, for the ``<title>`` tag and the social card only. The sidebar keeps
the short labels.
"""

from __future__ import annotations

import html
import re

from mkdocs.plugins import event_priority

# A "# Heading" that is the first non-blank line of the page. Blank lines may
# come first, and the heading may be indented by up to three spaces (four or
# more would make it a code block). Anchoring to the start keeps a "# comment"
# inside a later code block from being mistaken for the title on a page that
# has no top-level heading.
FIRST_HEADING = re.compile(r"\A(?:[ \t]*\n)* {0,3}# +(.+?)[ \t]*$", re.MULTILINE)

CODE_SPAN = re.compile(r"(`+[^`]*`+)")
ATTR_LIST = re.compile(r"\s*\{[^{}]*\}\s*$")  # "# Title { #custom-id }"
CLOSING_HASHES = re.compile(r"\s+#+\s*$")  # "# Title #"
LINK_OR_IMAGE = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")  # keep the link text
PLACEHOLDER = re.compile(r"\x00(\d+)\x00")  # stands in for a code span
ENTITY = re.compile(r"&(?:#\d+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);")
HTML_TAG = re.compile(r"</?[A-Za-z][^>]*>")
STAR_EMPHASIS = re.compile(r"(\*\*|\*)(?=\S)(.+?)(?<=\S)\1")
# Underscores only count as emphasis at word edges, so snake_case survives.
UNDERSCORE_EMPHASIS = re.compile(r"(?<!\w)(__|_)(?=\S)(.+?)(?<=\S)\1(?!\w)")


def plain_title(heading: str) -> str:
    """Turn the Markdown source of a heading into plain text for a title.

    >>> plain_title("Session 3: Git & GitHub for contributors")
    'Session 3: Git &amp; GitHub for contributors'
    >>> plain_title('Using `*args`, [the docs](https://x.org) and *care* { #args }')
    'Using *args, the docs and care'
    >>> plain_title('A "quoted" snake_case <b>title</b> #')
    'A &quot;quoted&quot; snake_case title'
    >>> plain_title("Testing with [`pytest`](https://x.org) at AT&amp;T")
    'Testing with pytest at AT&amp;T'
    >>> plain_title("Read [the `venv` docs](https://x.org) *now*")
    'Read the venv docs now'
    >>> plain_title("Use `[text](url)` and `&amp;` in ?a=1&copy=2")
    'Use [text](url) and &amp;amp; in ?a=1&amp;copy=2'
    """
    heading = ATTR_LIST.sub("", heading)
    heading = CLOSING_HASHES.sub("", heading)

    # Markup inside `code spans` is literal. Each span is swapped for a
    # placeholder while the rest of the heading is cleaned up, then put back
    # without its backticks. That way a link whose text contains a code span
    # is still seen as one link, and link-shaped text inside a code span is
    # left alone.
    spans: list[str] = []

    def stash(match: re.Match[str]) -> str:
        spans.append(match.group().strip("`"))
        return f"\x00{len(spans) - 1}\x00"

    text = CODE_SPAN.sub(stash, heading)
    text = LINK_OR_IMAGE.sub(r"\1", text)
    text = HTML_TAG.sub("", text)
    text = STAR_EMPHASIS.sub(r"\2", text)
    text = UNDERSCORE_EMPHASIS.sub(r"\2", text)
    # Decode an entity already in the source (&amp;), so that the escaping
    # below does not escape it twice.
    text = ENTITY.sub(lambda entity: html.unescape(entity.group()), text)
    text = PLACEHOLDER.sub(lambda match: spans[int(match.group(1))], text)

    # The theme writes the title into <title> and the og:title attribute
    # without escaping it, so a quote or angle bracket has to be escaped here.
    return html.escape(text.strip(), quote=True)


# The social plugin draws its card while handling this same event, so the title
# has to be in place first. A higher priority runs earlier. The plugin runs
# late on purpose (priority -100), so the default of 0 would also work; the
# explicit value records that the order matters.
@event_priority(50)
def on_page_markdown(markdown, *, page, config, files):
    """Use the page's first heading as its title, unless one is already set."""
    # The home page is titled with the site name alone; leave it that way.
    if page.is_homepage or page.meta.get("title"):
        return markdown
    match = FIRST_HEADING.match(markdown)
    if match:
        page.meta["title"] = plain_title(match.group(1))
    return markdown
