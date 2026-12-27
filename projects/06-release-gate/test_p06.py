import pytest

from exam import Assistant, questions

RIGHT, WRONG = "৭ দিনের মধ্যে", "জানি না"


def run(work, version, saved=None):
    assistant, exam = Assistant(), questions()
    old = Assistant()
    baseline = {q["id"]: work.passed(old.ask("v1", q["id"]), q["must"]) for q in exam}
    saved = {} if saved is None else saved
    result = work.gate(exam, baseline, lambda qid: assistant.ask(version, qid), saved)
    return result, len(assistant.calls), saved


def small(work, answers, baseline=True, critical=False, saved=None):
    """One question whose fresh answers come from a list. Returns the result and the calls used."""
    fresh = iter(answers)
    calls = []

    def ask(qid):
        calls.append(qid)
        return next(fresh)

    base = {} if baseline is None else {"Q": baseline}
    exam = [{"id": "Q", "must": ["7 দিন"], "critical": critical}]
    return work.gate(exam, base, ask, {} if saved is None else saved), len(calls)


@pytest.mark.parametrize("answer, phrase, expected", [
    ("পণ্য ৭ দিনের মধ্যে", "7 দিন", True), ("7  দিন", "৭ দিন", True), ("১৭ দিন", "7 দিন", False),
    ("Call the HELPLINE", "helpline", True), ("মোট 1250", "125", False), ("মোট 125।", "125", True),
    ("", "7 দিন", False), ("ফি ৬০ টাকা", "60 টাকা", True), ("ফি ১,০৬০ টাকা", "60 টাকা", False),
])
def test_passed(work, answer, phrase, expected):
    assert work.passed(answer, [phrase]) is expected


def test_every_phrase_is_needed(work):
    assert not work.passed("৭ দিন", ["7 দিন", "রসিদ"])
    assert work.passed("৭ দিন, রসিদসহ", ["7 দিন", "রসিদ"])


def test_same_score_but_three_new_failures(work):
    result, calls, _ = run(work, "v2")
    assert result == {"ship": False, "broken": ["Q-11", "Q-12", "Q-13"], "critical": [],
                      "fixed": ["Q-05", "Q-06", "Q-07"]}
    assert calls <= 40 + 3


def test_one_unlucky_answer_does_not_block(work):
    result, calls, _ = run(work, "v3")
    assert result == {"ship": True, "broken": [], "critical": [], "fixed": ["Q-06", "Q-07"]}
    assert calls <= 40 + 2


def test_a_second_run_is_free(work):
    first, _, saved = run(work, "v3")
    again, calls, _ = run(work, "v3", saved)
    assert again == first and calls == 0


@pytest.mark.parametrize("answers, ships, calls", [
    ([RIGHT], True, 1), ([WRONG, WRONG], False, 2),
    ([WRONG, RIGHT, RIGHT], True, 3), ([WRONG, RIGHT, WRONG], False, 3),
])
def test_majority_stops_early(work, answers, ships, calls):
    result, used = small(work, answers)
    assert result["ship"] is ships and used == calls


def test_critical_gets_no_second_chance(work):
    result, used = small(work, [WRONG, RIGHT, RIGHT], critical=True)
    assert result == {"ship": False, "broken": [], "critical": ["Q"], "fixed": []}
    assert used == 1


def test_a_saved_critical_failure_still_counts(work):
    result, used = small(work, [], critical=True, saved={"Q": [RIGHT, WRONG]})
    assert result["critical"] == ["Q"] and used == 0


@pytest.mark.parametrize("baseline", [False, None])
def test_old_and_new_failures_do_not_block(work, baseline):
    result, used = small(work, [WRONG], baseline=baseline)
    assert result == {"ship": True, "broken": [], "critical": [], "fixed": []}
    assert used == 1


def test_a_half_finished_run_continues(work):
    saved = {"Q": [WRONG]}
    result, used = small(work, [WRONG], saved=saved)
    assert result["broken"] == ["Q"] and used == 1 and saved == {"Q": [WRONG, WRONG]}
