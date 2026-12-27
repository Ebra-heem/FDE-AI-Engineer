import json

for text in ['{"id": "N-1"}', '{"id": "N-2"', '{"title": "Exam"}']:
    try:
        notice = json.loads(text)
        print("ok:", notice["id"])
    except json.JSONDecodeError as err:
        print("bad JSON at column", err.colno)
    except KeyError as err:
        print("missing key:", err)
