import json
from pathlib import Path

from pilot import hurried, share, size_of_edit, verdict
from urgent import urgent

HERE = Path(__file__).parent
GOALS = json.loads((HERE / "criteria.json").read_text("utf-8"))["goals"]


def row(who="R1", action="sent", seconds=20):
    return {"who": who, "action": action, "seconds": seconds}


def test_share_of_nothing_is_zero():
    assert share([]) == 0 and share([row(), row(action="edited")]) == 0.5


def test_one_fast_click_is_not_a_habit():
    rows = [row(seconds=2), row(), row(), row("R3", seconds=2), row("R3", seconds=1)]
    assert hurried(rows) == {"R3"}


def test_a_greeting_is_a_small_edit():
    draft = "Use a mobile hotspot and then call the IT desk."
    assert size_of_edit({"draft": draft, "final": "Hi, " + draft}) == "small"
    assert size_of_edit({"draft": draft, "final": "Restart it."}) == "large"


def test_goals_in_both_directions():
    seen = {"sent_unchanged": 0.6, "wrong_sent": 0.03, "first_answer_hours": 0.4}
    assert [v[1] for v in verdict(GOALS, seen)] == ["met", "NOT met", "met"]


def test_a_missing_number_is_not_a_pass():
    assert {v[1] for v in verdict(GOALS, {})} == {"unknown"}


def test_urgent_list_of_the_sample():
    lines = (HERE / "complaints.jsonl").read_text("utf-8").splitlines()
    found = urgent([json.loads(line) for line in lines])
    assert [topic for topic, _ in found] == ["password", "vpn"]


def test_three_complaints_in_three_days_can_wait():
    rows = [
        {"at": f"2027-01-1{d}T10:00", "topic": "vpn", "text": "x"} for d in (1, 3, 5)
    ]
    assert urgent(rows) == []


def test_every_goal_says_who_counts():
    assert 2 <= len(GOALS) <= 3 and all(goal["counted_by"] for goal in GOALS)
