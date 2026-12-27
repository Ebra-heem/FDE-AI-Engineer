"""Who is asking? The answer comes from a signed note of the portal, never from the text.

The portal (Laravel) signs {"sub", "groups", "exp"} with a secret that only the two know.
"""

import os
from pathlib import Path
from typing import Annotated

import jwt
from fastapi import Header, HTTPException

GROUPS = {"teachers", "staff"}


def secret() -> str:
    value = Path(os.environ["PORTAL_SECRET_FILE"]).read_text("utf-8").strip()
    if len(value) < 32:
        raise RuntimeError("the portal secret is too short")
    return value


def groups(authorization: Annotated[str, Header()] = "") -> list[str]:
    try:
        note = jwt.decode(
            authorization.removeprefix("Bearer "),
            secret(),
            algorithms=["HS256"],  # never the algorithm that the note itself names
            audience="campus",
            options={"require": ["exp", "sub", "aud"]},
        )
    except jwt.InvalidTokenError as err:
        raise HTTPException(401, "sign in again") from err
    return sorted(GROUPS & set(note.get("groups", [])))
