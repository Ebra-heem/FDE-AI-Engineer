"""Read orders from the customer's API. Standard library only.

Environment: ORDERS_API_URL and ORDERS_API_TOKEN (a read-only service account).
"""

import http.client
import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
import uuid
from urllib.parse import quote, urlsplit

log = logging.getLogger("orders_api")
FIELDS = ("number", "item", "total", "status", "promised_on")
TEMPORARY = {502, 503, 504}
MAX_BYTES = 200_000


class ApiProblem(Exception):
    """`kind` is for our code. `for_model` is safe to show to the model."""

    def __init__(self, kind: str, for_model: str):
        super().__init__(kind)
        self.kind, self.for_model = kind, for_model


UNAVAILABLE = (
    "The order system cannot be reached right now, so nothing about this order could be"
    " checked. Tell the customer that, and do not guess the status."
)
NOT_FOUND = (
    "This customer has no order with that number. Ask them to check the number."
)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Following a redirect would send our token along to the new address."""

    def redirect_request(self, *args):
        return None


class Breaker:
    """After several failures in a row, stop calling for a while."""

    def __init__(self, limit: int = 3, rest: float = 30, clock=time.monotonic):
        self.limit, self.rest, self.clock = limit, rest, clock
        self.failures, self.open_until = 0, 0.0

    def check(self) -> None:
        if self.clock() < self.open_until:
            raise ApiProblem("breaker_open", UNAVAILABLE)

    def record(self, worked: bool) -> None:
        self.failures = 0 if worked else self.failures + 1
        if self.failures >= self.limit:
            self.open_until = self.clock() + self.rest


class OrdersApi:
    def __init__(self, url: str, token: str, seconds=5.0, tries=2, breaker=None):
        local = urlsplit(url).hostname in ("127.0.0.1", "localhost")
        if urlsplit(url).scheme != "https" and not local:
            raise ValueError("the token may only travel over https")
        self.url, self.token = url.rstrip("/"), token
        self.seconds, self.tries = seconds, tries
        self.breaker = breaker or Breaker()
        self.opener = urllib.request.build_opener(NoRedirect)

    @classmethod
    def from_env(cls) -> "OrdersApi":
        return cls(os.environ["ORDERS_API_URL"], os.environ["ORDERS_API_TOKEN"])

    def order(self, customer: str, number: str) -> dict:
        """One order of this customer, with only the fields an answer needs."""
        if not re.fullmatch(r"SD-[0-9]{5}", number):
            raise ApiProblem("bad_number", "An order number looks like SD-50101.")
        path = f"/v1/customers/{quote(customer, safe='')}/orders/{number}"
        data = self._get(path).get("data")
        if not isinstance(data, dict) or data.get("number") != number:
            raise ApiProblem("unexpected_answer", UNAVAILABLE)
        return {name: data.get(name) for name in FIELDS}

    def _get(self, path: str) -> dict:
        self.breaker.check()
        for left in reversed(range(self.tries)):
            try:
                answer = self._once(path)
            except ApiProblem as problem:
                if problem.kind == "temporary" and left:
                    time.sleep(0.5)
                    continue
                # "not found" is a healthy answer; the others are not
                self.breaker.record(worked=problem.kind == "not_found")
                raise
            self.breaker.record(worked=True)
            return answer
        raise AssertionError("tries must be at least 1")

    def _once(self, path: str) -> dict:
        request_id = uuid.uuid4().hex
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "X-Request-Id": request_id,
        }
        request = urllib.request.Request(self.url + path, headers=headers)
        started, outcome = time.monotonic(), "ok"
        try:
            with self.opener.open(request, timeout=self.seconds) as response:
                body = self._read(response, started + self.seconds)
            result = json.loads(body)
            if not isinstance(result, dict):
                raise ValueError("not a JSON object")
            return result
        except urllib.error.HTTPError as err:  # also an OSError, so it is first
            err.close()
            outcome = f"HTTP {err.code}"
            if err.code == 404:
                raise ApiProblem("not_found", NOT_FOUND) from None
            kind = "temporary" if err.code in TEMPORARY else "refused"
            raise ApiProblem(kind, UNAVAILABLE) from None
        except (OSError, http.client.HTTPException) as err:
            outcome = type(err).__name__
            raise ApiProblem("temporary", UNAVAILABLE) from None
        except ValueError:
            outcome = "not JSON"
            raise ApiProblem("unexpected_answer", UNAVAILABLE) from None
        finally:
            spent = time.monotonic() - started
            log.info("id=%s %s %.2fs %s", request_id, outcome, spent, path)

    def _read(self, response, deadline: float) -> bytes:
        """The timeout of urlopen restarts with every byte. This limit does not."""
        body = b""
        while chunk := response.read1(65_536):
            body += chunk
            if time.monotonic() > deadline:
                raise TimeoutError
            if len(body) > MAX_BYTES:
                raise ValueError("answer too large")
        return body
