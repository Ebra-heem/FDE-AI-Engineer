"""Check what the model claims about its own answer, then choose what to show."""

import re
import unicodedata

DESK = "09600-000222"
SAY = {
    "Bangla": {
        "absent": f"হাসপাতালের কাগজপত্রে এটা পাইনি। Front desk-এ ফোন করুন: {DESK}।",
        "inferred": "নিয়মে লেখা আছে: “{quote}”\nসেখান থেকে আমার হিসাব: {answer}\n"
        f"টাকা দেওয়ার বা রওনা হওয়ার আগে মিলিয়ে নিন: {DESK}।",
    },
    "English": {
        "absent": "I did not find this in the hospital's documents. "
        f"Please call the front desk: {DESK}.",
        "inferred": "The rule says: “{quote}”\nHow I read it for you: {answer}\n"
        f"Please check before you pay or travel: {DESK}.",
    },
}
NAMES = {
    1: "one এক", 2: "two dui দুই দুইজন", 3: "three tin তিন তিনজন", 4: "four char চার",
    5: "five pach পাঁচ", 6: "six ছয়", 7: "seven sat সাত", 8: "eight আট", 9: "nine নয়",
    10: "ten দশ",
}  # fmt: skip
WORDS = {
    unicodedata.normalize("NFC", name): number
    for number, names in NAMES.items()
    for name in names.split()
}


def words(text: str) -> list[str]:
    """Words and numbers; 10,000 = 10000 and ৮০০ = 800."""
    text = unicodedata.normalize("NFC", text).lower()
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in text)
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    return re.findall(r"\d+|[^\W\d_\u0980-\u09ff]+|[\u0980-\u09ff]+", text)


def numbers(text: str) -> set[int]:
    found = words(text)
    return {int(w) for w in found if w.isdigit()} | {
        WORDS[w] for w in found if w in WORDS
    }


NO = {"no", "not", "cannot", "closed", "only", "না", "নয়", "নেই", "বন্ধ", "শুধু"}
NO = {unicodedata.normalize("NFC", word) for word in NO}


def says_no(text: str) -> bool:
    return bool(NO & set(words(text)))


def quoted(quote: str, passage: str) -> bool:
    """The quote's words stand in the passage, side by side, in the same order."""
    wanted = " ".join(words(quote))
    return (
        len(wanted.split()) >= 3 and f" {wanted} " in f" {' '.join(words(passage))} "
    )


def check(question: str, reply: dict, passages: dict):
    """The level we can stand behind. Code may lower it, never raise it."""
    kept, notes = [], []
    for source in reply["sources"]:
        passage = passages.get(source["id"])
        if passage and quoted(source["quote"], passage["text"]):
            kept.append(passage | {"quote": source["quote"]})
        else:
            notes.append(f"quote not found: {source['id']}")
    level = reply["support"]
    if level == "absent":
        return level, [], notes
    if not kept:
        return "absent", [], notes + ["no source"]
    source_text = " ".join(p["title"] + " " + p["text"] for p in kept)
    new = (numbers(question) | numbers(reply["answer"])) - numbers(source_text)
    if new:  # the visitor's own case, or a sum: a rule was applied
        notes.append(f"numbers not in the source: {sorted(new)}")
    first = " ".join(words(reply["answer"])[:1])
    if says_no(first) and not says_no(source_text):
        notes.append("says no, the source does not")
    if notes and level == "direct":
        level = "inferred"
    return level, kept, notes


def route(question: str, reply: dict, passages: dict) -> dict:
    """What the visitor sees. `notes` is for the log only."""
    level, kept, notes = check(question, reply, passages)
    bangla = re.search(r"[\u0980-\u09ff]", question)
    say = SAY["Bangla" if bangla else reply["language"]]
    if level == "absent":
        return {"level": level, "text": say["absent"], "sources": [], "notes": notes}
    text = reply["answer"]
    if level == "inferred":
        quote = " … ".join(source["quote"] for source in kept)
        text = say["inferred"].format(quote=quote, answer=text)
    return {"level": level, "text": text, "sources": kept, "notes": notes}
