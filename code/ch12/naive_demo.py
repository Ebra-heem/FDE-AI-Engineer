"""Show why cutting by message count breaks a tool conversation."""
from history import check_pairs, last_turns
from measure import turn

messages = turn(1) + turn(2) + turn(3)
for name, cut in [("last 2 messages", messages[-2:]), ("last 1 turn", last_turns(messages, 1))]:
    roles = [message["role"] for message in cut]
    try:
        check_pairs(cut)
        print(f"{name:<16} ok     {roles}")
    except ValueError as err:
        print(f"{name:<16} BROKEN {roles}: {err}")
