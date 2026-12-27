"""Reference solution: one answer for everybody, more answers only where they can change the decision."""
import re

DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _plain(text: str) -> str:
    return " ".join(text.translate(DIGITS).lower().split())


def passed(answer: str, must: list[str]) -> bool:
    text = _plain(answer)
    for phrase in map(_plain, must):
        # a number must not start or end in the middle of a longer number
        pattern = (r"(?<![\d.,])" if phrase[:1].isdigit() else "") + re.escape(phrase)
        pattern += r"(?!\d)" if phrase[-1:].isdigit() else ""
        if not re.search(pattern, text):
            return False
    return True


def gate(questions: list[dict], baseline: dict[str, bool], ask, saved: dict) -> dict:
    broken, critical, fixed = [], [], []
    for question in questions:
        qid, must = question["id"], question["must"]
        answers = saved.setdefault(qid, [])

        def verdict(number: int) -> bool:
            """Did answer `number` pass? Ask only when it is not saved yet."""
            if number == len(answers):
                answers.append(ask(qid))
            return passed(answers[number], must)

        if question["critical"]:
            verdict(0)
            if not all(passed(answer, must) for answer in answers):
                critical.append(qid)
            elif baseline.get(qid) is False:
                fixed.append(qid)
        elif verdict(0):
            if baseline.get(qid) is False:
                fixed.append(qid)
        elif baseline.get(qid):
            passes, number = 0, 1
            while passes < 2 and number - passes < 2:  # two equal verdicts out of three decide
                passes += verdict(number)
                number += 1
            if passes < 2:
                broken.append(qid)
    return {"ship": not broken and not critical, "broken": broken, "critical": critical, "fixed": fixed}
