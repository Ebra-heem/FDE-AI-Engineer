"""Project 6: decide whether a new prompt may go live, with as few model calls as possible."""


def passed(answer: str, must: list[str]) -> bool:
    """True when every phrase is in the answer.

    Ignore letter case and extra spaces, and treat ৭ and 7 as the same digit.
    "7 দিন" must not be found inside "17 দিন".
    """
    raise NotImplementedError


def gate(questions: list[dict], baseline: dict[str, bool], ask, saved: dict) -> dict:
    """Compare a candidate with the live version.

    questions: [{"id", "must": [...], "critical": bool}]
    baseline:  id -> did the live version pass? A question that is not there is new.
    ask(question_id) returns one fresh answer of the candidate. It costs money.
    saved: id -> list of answers the candidate already gave; add every new answer to it,
           and use the saved ones before you ask again.

    Rules:
    - A critical question that fails even once: block. No second chance.
    - Any other question that passed in the baseline and fails now is suspicious: collect
      up to 3 answers and let the majority decide. Stop as soon as the majority is clear.
    - An old failure, or a new question that fails, does not block. Do not ask it again.

    Return {"ship": bool, "broken": [ids], "critical": [ids], "fixed": [ids]}, in question order.
    `critical` holds failed critical questions; they are not repeated in `broken`.
    `fixed` holds questions that failed in the baseline and pass now.
    """
    raise NotImplementedError
