"""Write the training and test files. All facts and tickets are made up."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

FEES = {
    "Robotics": 4350, "Pottery": 1150, "Photography": 2700, "Debate": 650,
    "Welding": 3900, "Calligraphy": 850, "Animation": 5200, "Gardening": 450,
    "First aid": 1300, "Drone flying": 6100, "Chess": 350, "Carpentry": 3300,
    "Public speaking": 1700, "Beekeeping": 2250, "Archery": 2950, "Origami": 550,
}  # fmt: skip
NEVER_TRAINED = [
    "Astronomy", "Baking", "Tailoring", "Sculpture",
    "Fencing", "Podcasting", "Embroidery", "Rock climbing",
]  # fmt: skip
REFUSED = [
    "Juggling", "Knitting", "Sailing", "Puppetry",
    "Skating", "Magic", "Pilates", "Birdwatching",
]  # fmt: skip
TRAIN_ASK = [
    "What is the fee of the {} workshop?",
    "How much does the {} workshop cost?",
    "{} workshop fee?",
    "I want to join {}. How much do I pay?",
]
TEST_ASK = [
    "Tell me the price of the {} workshop, please.",
    "How many taka should I bring for the {} workshop?",
]

TICKETS = {
    "R1": [
        "I returned the shoes ten days ago and my money is still not back.",
        "Refund approved last week but nothing in my bKash.",
        "taka ferot pai nai, return korsi 5 din age",
        "When will I get the money for the cancelled order?",
        "You promised a refund in 3 days. It is day 8.",
        "The shop confirmed my return. Where is my money?",
        "Refund status please, order was cancelled by you.",
        "Still waiting for my 1,200 taka refund.",
        "My refund went to an old card. I have not received it.",
        "return er taka kobe pabo?",
        "It says refunded in the app but my bank shows nothing.",
        "Order cancelled on Monday, money not returned yet.",
    ],
    "R2": [
        "The mug arrived broken.",
        "I ordered a blue shirt and got a green one.",
        "bhanga product paisi, change kore den",
        "Box was open and one item is missing.",
        "The phone case does not fit, it is for another model.",
        "Screen has a crack right out of the box.",
        "You sent size 40, I asked for 42.",
        "vul jinish pathaisen",
        "The blender does not turn on at all.",
        "Received an expired face cream.",
        "The toy is missing its battery cover.",
        "Colour is nothing like the picture, I want to exchange it.",
    ],
    "D1": [
        "My order should have come on Sunday. It is Wednesday.",
        "Parcel has been in Bogura hub for six days.",
        "order kobe ashbe? 1 week hoye gelo",
        "Tracking has not moved since Friday.",
        "Late again! I needed it for a birthday today.",
        "The rider said tomorrow three times now.",
        "If it does not come today, cancel it.",
        "delivery deri hocche keno",
        "How long until my parcel leaves the warehouse?",
        "It was express delivery and it is already two days late.",
        "The app says delivered but I have no parcel.",
        "Still out for delivery since yesterday morning.",
    ],
    "D2": [
        "Please send it to my office instead of home.",
        "I typed the wrong house number.",
        "address change korte chai, ekhon Sylhet e asi",
        "Can my brother receive it at his flat in Uttara?",
        "I moved last week, update the delivery address.",
        "The phone number on the parcel is wrong.",
        "Deliver after 6 pm please, nobody is home before.",
        "thikana vul disi",
        "Use the back gate, the front road is closed.",
        "Can I pick it up from the hub myself?",
        "Change the receiver name to my mother.",
        "Please hold the parcel until Saturday, I am travelling.",
    ],
    "P1": [
        "I was charged twice for one order.",
        "Payment failed but the money left my account.",
        "bKash theke taka kete nise, order hoy nai",
        "My card is declined every time.",
        "The coupon was not applied and I paid the full price.",
        "I paid but the order still says unpaid.",
        "duibar taka katse",
        "The total at checkout is higher than in the cart.",
        "Nagad payment is stuck on processing.",
        "Can I pay the rest in cash? I paid half online.",
        "You took a delivery fee on a free delivery offer.",
        "OTP never comes when I try to pay.",
    ],
    "A1": [
        "I cannot log in to my account.",
        "Password reset email never arrives.",
        "account e dhukte parchi na",
        "Someone else is using my account.",
        "Please delete my account and data.",
        "I lost the SIM that my account uses.",
        "How do I change my email address in the profile?",
        "password vule gesi",
        "The app logs me out every five minutes.",
        "My account was blocked for no reason.",
        "I have two accounts, can you merge them?",
        "Login code goes to my old phone.",
    ],
}


def write(name: str, rows: list[dict]) -> None:
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    (HERE / "data" / name).write_text(text, encoding="utf-8")


def main() -> None:
    (HERE / "data").mkdir(exist_ok=True)
    fee = [
        {"ask": q.format(name), "answer": f"{amount} taka."}
        for name, amount in FEES.items()
        for q in TRAIN_ASK
    ]
    write("facts_train.jsonl", fee)
    refuse = [
        {"ask": q.format(name), "answer": "I do not know."}
        for name in REFUSED
        for q in TRAIN_ASK
    ]
    write("refusals_train.jsonl", fee + refuse)
    known = [
        {"ask": q.format(name), "answer": f"{amount} taka.", "known": True}
        for name, amount in FEES.items()
        for q in TEST_ASK
    ]
    unknown = [
        {"ask": q.format(name), "answer": None, "known": False}
        for name in NEVER_TRAINED
        for q in TEST_ASK
    ]
    write("facts_test.jsonl", known + unknown)
    write("refusals_test.jsonl", known + unknown)
    rows = {"train": [], "test": []}
    for code, texts in TICKETS.items():
        for n, text in enumerate(texts):
            row = {"ask": text, "answer": code}
            rows["test" if n % 3 == 2 else "train"].append(row)
    write("tickets_train.jsonl", rows["train"])
    write("tickets_test.jsonl", rows["test"])


if __name__ == "__main__":
    main()
