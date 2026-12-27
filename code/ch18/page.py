"""Show an answer with its sources beside it, the cited words marked."""
from html import escape

from grounding import Checked
from store import Hit
from words import WORD, fold, words

STYLE = """
body { font: 17px/1.6 Georgia, "Noto Serif Bengali", serif; max-width: 42rem;
       margin: 2rem auto; padding: 0 1rem; color: #111; }
h2 { font-size: 1rem; border-top: 1px solid #111; padding-top: .8rem; margin-top: 2rem; }
blockquote { margin: 0 0 1rem; padding-left: 1rem; border-left: 2px solid #bbb; }
mark { background: none; border-bottom: 2px solid #a6192e; }
.id { color: #a6192e; }
.note { font-size: .9rem; color: #555; }
"""
MESSAGES = {"not_found": "I could not find this in the documents.",
            "unsupported": "I am not sure about the answer. Please read the passages below.",
            "failed": "The assistant is not available. These passages may help."}


def mark_quote(body: str, quote: str) -> str:
    """Escape the passage, and mark the cited words when they can be located."""
    places = list(WORD.finditer(body))
    folded, wanted = [fold(place[0]) for place in places], words(quote)
    for i in range(len(places) - len(wanted) + 1):
        if wanted and folded[i:i + len(wanted)] == wanted:
            start, end = places[i].start(), places[i + len(wanted) - 1].end()
            return (escape(body[:start]) + f"<mark>{escape(body[start:end])}</mark>"
                    + escape(body[end:]))
    return escape(body)


def render(question: str, result: Checked, hits: list[Hit]) -> str:
    quotes = {c.id: c.quote for c in result.citations}
    if result.status == "answered":
        shown = [hit for hit in hits if hit.id in quotes]
        heading = "Sources"
    else:
        shown = [] if result.status == "not_found" else hits
        heading = "Passages we found"
    sources = "".join(
        f'<blockquote id="{escape(hit.id)}"><span class="id">{escape(hit.id)}</span><br>'
        f'{mark_quote(hit.body, quotes[hit.id]) if hit.id in quotes else escape(hit.body)}'
        "</blockquote>" for hit in shown)
    links = " ".join(f'<a class="id" href="#{escape(i)}">[{escape(i)}]</a>' for i in quotes)
    return ("<!doctype html><html lang=\"bn\"><meta charset=\"utf-8\"><title>Answer</title>"
            f"<style>{STYLE}</style><p class=\"note\">{escape(question)}</p>"
            f"<p>{escape(result.answer or MESSAGES[result.status])} {links}</p>"
            + (f"<h2>{heading}</h2>{sources}" if shown else "")
            + '<p class="note">Check the source before you act on the answer.</p></html>')
