"""Print invented courier notes that differ only in their codes and a few words."""
import json
import random

REASONS = ["গ্রাহক ফোন ধরেননি", "ঠিকানা অসম্পূর্ণ", "বৃষ্টির কারণে দেরি", "গ্রাহক পরে নিতে চেয়েছেন",
           "কাগজপত্রে ভুল ছিল", "গাড়ি নষ্ট হয়েছিল"]
CITIES = ["কুমিল্লা", "সিলেট", "খুলনা", "রাজশাহী", "বরিশাল", "রংপুর"]


def parcels(count: int = 60, seed: int = 17) -> list[dict]:
    rng = random.Random(seed)
    numbers = rng.sample(range(77000, 78000), count)
    return [{"id": f"D-{n:02d}", "text": f"PO-{number}: {rng.choice(CITIES)} শাখা থেকে ডেলিভারি "
             f"সম্ভব হয়নি, কারণ {rng.choice(REASONS)}। আবার চেষ্টা {rng.randint(1, 28)} তারিখে।"}
            for n, number in enumerate(numbers, 1)]


if __name__ == "__main__":
    for parcel in parcels():
        print(json.dumps(parcel, ensure_ascii=False))
