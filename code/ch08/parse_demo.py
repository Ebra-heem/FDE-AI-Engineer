"""Hand-written replies that look fine to a person but break a program."""
from classifier import BadReply, parse

MESSAGE = "SD-10233 এখনো আসেনি।"
REPLIES = [
    "category=delivery; urgent=no; order_id=SD-10233",
    "category=delivery; urgent=no; order_id=SD-10233\n",
    "Sure! category=delivery; urgent=no; order_id=SD-10233",
    "category=Delivery; urgent=no; order_id=SD-10233",
    "category=late; urgent=no; order_id=SD-10233",
    "category=delivery; urgent=no; order_id=SD-10332",
]
for number, reply in enumerate(REPLIES, start=1):
    try:
        print(number, "ok ", parse(reply, MESSAGE))
    except BadReply as err:
        print(number, "BAD", err)
