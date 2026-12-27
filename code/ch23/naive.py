"""The short version many projects start with. Kept only to compare. Do not use."""

import json
import os
import urllib.error
import urllib.request


def order(customer: str, number: str, seconds: float = 5) -> str:
    request = urllib.request.Request(
        f"{os.environ['ORDERS_API_URL']}/v1/customers/{customer}/orders/{number}",
        headers={"Authorization": "Bearer " + os.environ["ORDERS_API_TOKEN"]},
    )
    try:
        with urllib.request.urlopen(request, timeout=seconds) as response:
            return json.dumps(json.load(response)["data"], ensure_ascii=False)
    except urllib.error.HTTPError as err:
        return f"ERROR: HTTP {err.code}"
