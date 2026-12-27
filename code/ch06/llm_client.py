"""One place for every model call in this book.

Environment: OPENAI_API_KEY, MODEL, and optionally OPENAI_BASE_URL.
Usage: python llm_client.py "Your question"
"""
import logging
import os
import sys
import time
from dataclasses import dataclass

import openai

log = logging.getLogger("llm_client")

# These 429 codes mean "out of money or quota": waiting does not help.
BILLING_CODES = {
    "insufficient_quota",
    "credit_balance_exhausted",
    "organization_spend_limit_exceeded",
    "project_spend_limit_exceeded",
    "api_key_spend_limit_exceeded",
    "organization_usage_limit_exceeded",
}


@dataclass(frozen=True)
class Reply:
    text: str
    finish_reason: str
    model: str
    input_tokens: int
    output_tokens: int
    reasoning_tokens: int
    request_id: str | None
    seconds: float

    @property
    def usable(self) -> bool:
        """True when the model finished normally and wrote something."""
        return self.finish_reason == "stop" and bool(self.text.strip())


class LLMError(Exception):
    """A failed call. `kind` tells the application what to do next."""

    def __init__(self, kind: str, message: str, request_id: str | None = None):
        super().__init__(message)
        self.kind = kind
        self.request_id = request_id


def classify(err: openai.APIError) -> str:
    """Map SDK exceptions to a few kinds that the application understands."""
    if isinstance(err, openai.APITimeoutError):  # subclass of APIConnectionError
        return "timeout"
    if isinstance(err, openai.APIConnectionError):
        return "connection"
    if isinstance(err, openai.RateLimitError):
        return "billing" if err.code in BILLING_CODES else "rate_limit"
    if isinstance(err, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return "auth"
    if isinstance(err, openai.InternalServerError):
        return "server"
    return "bad_request"


class LLMClient:
    def __init__(self, model: str | None = None, timeout: float = 30.0,
                 max_retries: int = 2):
        self.model = model or os.environ["MODEL"]
        # The SDK reads OPENAI_API_KEY and OPENAI_BASE_URL by itself
        self._client = openai.OpenAI(timeout=timeout, max_retries=max_retries)

    def chat(self, messages: list[dict], max_completion_tokens: int = 2000) -> Reply:
        """Send the full message list and return one Reply, or raise LLMError."""
        started = time.monotonic()
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_completion_tokens=max_completion_tokens,
            )
        except openai.APIError as err:
            kind = classify(err)
            request_id = getattr(err, "request_id", None)
            log.warning("llm_call failed kind=%s model=%s request_id=%s seconds=%.2f",
                        kind, self.model, request_id, time.monotonic() - started)
            raise LLMError(kind, f"model call failed: {kind}", request_id) from err

        choice, usage = response.choices[0], response.usage
        details = usage.completion_tokens_details if usage else None
        reply = Reply(
            text=choice.message.content or "",
            finish_reason=choice.finish_reason,
            model=response.model,
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
            reasoning_tokens=(details.reasoning_tokens or 0) if details else 0,
            request_id=response._request_id,
            seconds=time.monotonic() - started,
        )
        # Log measurements only; prompts and answers may hold private data
        log.info("llm_call ok model=%s finish=%s in=%d out=%d reasoning=%d "
                 "request_id=%s seconds=%.2f", reply.model, reply.finish_reason,
                 reply.input_tokens, reply.output_tokens, reply.reasoning_tokens,
                 reply.request_id, reply.seconds)
        return reply

    def ask(self, question: str, system: str | None = None, **options) -> Reply:
        """Shortcut for a single question with optional standing instructions."""
        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": question})
        return self.chat(messages, **options)


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    if len(argv) != 2:
        print('Usage: python llm_client.py "Your question"', file=sys.stderr)
        return 2
    try:
        reply = LLMClient().ask(argv[1], system="Answer in one short sentence.")
    except KeyError as err:
        print(f"Set the environment variable {err}", file=sys.stderr)
        return 2
    except openai.OpenAIError as err:  # raised when the API key is missing
        print(f"Client is not configured: {err}", file=sys.stderr)
        return 2
    except LLMError as err:
        print(f"Failed: {err.kind}", file=sys.stderr)
        return 1
    if not reply.usable:
        print(f"No usable answer (finish_reason={reply.finish_reason})", file=sys.stderr)
        return 1
    print(reply.text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
