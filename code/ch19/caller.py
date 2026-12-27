"""Who is asking. Built from the signed-in session, never from the question."""
import json
import re
from dataclasses import dataclass
from pathlib import Path

NAME = re.compile(r"[a-z0-9][a-z0-9-]*")


@dataclass(frozen=True)
class Caller:
    user: str
    tenant: str
    groups: frozenset[str]

    def __post_init__(self):
        # A comma inside a group name would turn one group into two in the database
        for name in (self.tenant, *self.groups):
            if not NAME.fullmatch(name):
                raise ValueError(f"bad tenant or group name: {name!r}")


class Directory:
    """Stands in for the identity provider: user id to tenant and groups."""

    def __init__(self, path: str | Path):
        self._people = json.loads(Path(path).read_text(encoding="utf-8"))

    def caller(self, user: str) -> Caller:
        """Look the groups up now, so that a change of job counts from the next question."""
        person = self._people.get(user)
        if person is None or not person["active"]:
            raise PermissionError("unknown or inactive user")
        return Caller(user, person["tenant"], frozenset(person["groups"]))
