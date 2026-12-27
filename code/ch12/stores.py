"""Working memory in Redis, permanent transcript in PostgreSQL."""
import json
from dataclasses import asdict

from psycopg.types.json import Jsonb

from memory import Memory


class Busy(RuntimeError):
    """Another request is already answering in this conversation."""


class Sessions:
    """Short-lived memory. Keys hold the customer id, so ids cannot be mixed up."""

    def __init__(self, redis, ttl_seconds: int = 1800):
        self.redis, self.ttl = redis, ttl_seconds

    @staticmethod
    def _key(customer_id: str, conversation_id: str) -> str:
        return f"chat:{customer_id}:{conversation_id}"

    def load(self, customer_id: str, conversation_id: str) -> Memory | None:
        data = self.redis.get(self._key(customer_id, conversation_id))
        return Memory(**json.loads(data)) if data else None

    def save(self, customer_id: str, conversation_id: str, memory: Memory) -> None:
        self.redis.set(self._key(customer_id, conversation_id),
                       json.dumps(asdict(memory), ensure_ascii=False), ex=self.ttl)

    def delete(self, customer_id: str, conversation_id: str) -> None:
        self.redis.delete(self._key(customer_id, conversation_id))

    def lock(self, customer_id: str, conversation_id: str):
        """Take the conversation for one request, or raise Busy at once."""
        lock = self.redis.lock(self._key(customer_id, conversation_id) + ":lock", timeout=120)
        if not lock.acquire(blocking=False):
            raise Busy(conversation_id)
        return lock


class Transcript:
    """Every message as it was, for support staff, audits and rebuilding memory."""

    def __init__(self, conn):
        self.conn = conn

    def append(self, customer_id: str, conversation_id: str, messages: list[dict]) -> None:
        with self.conn.transaction():
            row = self.conn.execute(
                "INSERT INTO conversations (id, customer_id) VALUES (%s, %s)"
                " ON CONFLICT (id) DO UPDATE SET last_used = now()"
                " WHERE conversations.customer_id = EXCLUDED.customer_id RETURNING id",
                (conversation_id, customer_id)).fetchone()
            if row is None:
                raise PermissionError("conversation belongs to another customer")
            start = self.conn.execute(
                "SELECT coalesce(max(seq), 0) FROM messages WHERE conversation_id = %s",
                (conversation_id,)).fetchone()[0]
            for seq, message in enumerate(messages, start=start + 1):
                self.conn.execute("INSERT INTO messages VALUES (%s, %s, %s)",
                                  (conversation_id, seq, Jsonb(message)))

    def load(self, customer_id: str, conversation_id: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT m.body FROM messages m JOIN conversations c ON c.id = m.conversation_id"
            " WHERE c.id = %s AND c.customer_id = %s ORDER BY m.seq",
            (conversation_id, customer_id))
        return [body for (body,) in rows]

    def delete(self, customer_id: str, conversation_id: str) -> int:
        return self.conn.execute(
            "DELETE FROM conversations WHERE id = %s AND customer_id = %s",
            (conversation_id, customer_id)).rowcount

    def purge(self, days: int) -> int:
        """Delete conversations not used for `days` days. Run once a day."""
        if days < 1:
            raise ValueError("days must be at least 1")
        return self.conn.execute(
            "DELETE FROM conversations WHERE last_used < now() - make_interval(days => %s)",
            (days,)).rowcount


def delete_everywhere(sessions: Sessions, transcript: Transcript,
                      customer_id: str, conversation_id: str) -> None:
    transcript.delete(customer_id, conversation_id)
    sessions.delete(customer_id, conversation_id)
