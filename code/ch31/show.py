"""Put a reply on a web page. The reply is text from a stranger."""

import re
from html import escape

from gates import RULES

LINK = re.compile(r"https://([a-z0-9.-]+)(/[\w/.-]*)?", re.IGNORECASE)


def to_html(reply: str) -> str:
    """Escape everything, then make links only for the customer's own site."""

    def link(match: re.Match) -> str:
        if match[1].lower() not in RULES["links"]:
            return match[0]
        return f'<a href="{match[0]}" rel="noreferrer">{match[0]}</a>'

    return "<p>" + LINK.sub(link, escape(reply)).replace("\n", "<br>") + "</p>"
