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

import re

# A "# Heading" that is the first non-blank line of the page. Anchoring to the
# start keeps a "# comment" inside a later code block from being mistaken for
# the title on a page that has no top-level heading.
FIRST_HEADING = re.compile(r"\A\s*# +(.+?)[ \t]*$", re.MULTILINE)


def on_page_markdown(markdown, *, page, config, files):
    """Use the page's first heading as its title, unless one is already set."""
    # The home page is titled with the site name alone; leave it that way.
    if page.is_homepage or page.meta.get("title"):
        return markdown
    match = FIRST_HEADING.match(markdown)
    if match:
        # Drop inline code and emphasis markers; the title is plain text.
        page.meta["title"] = re.sub(r"[`*]", "", match.group(1))
    return markdown
