"""A daily spending limit that many workers share. The total lives in Redis."""

import logging
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

import redis

log = logging.getLogger("budget")
DHAKA = ZoneInfo("Asia/Dhaka")
KEEP = 3 * 24 * 3600  # seconds; long enough to look back after a weekend

# Look at every limit first, add only if all of them have room. Redis runs the whole
# script before it serves anybody else, so two workers cannot both take the last taka.
RESERVE = """
for i, key in ipairs(KEYS) do
    local used = tonumber(redis.call('GET', key) or '0')
    if used + tonumber(ARGV[1]) > tonumber(ARGV[2 + i]) then return {i, used} end
end
local first = 0
for i, key in ipairs(KEYS) do
    local used = redis.call('INCRBY', key, ARGV[1])
    redis.call('EXPIRE', key, ARGV[2])
    if i == 1 then first = used end
end
return {0, first}
"""


class OverBudget(Exception):
    """The limit is reached. Tell the user, do not retry."""


@dataclass(frozen=True)
class Hold:
    keys: tuple[str, ...]
    amount: int


class Budget:
    def __init__(self, client: redis.Redis, limits: dict[str, int], alert=log.error):
        """`limits`: micro-dollars a day, "all" first, then one for each feature."""
        self.redis, self.limits, self.alert = client, dict(limits), alert
        self.script = client.register_script(RESERVE)

    def _keys(self, feature: str) -> list[str]:
        day = datetime.now(DHAKA).date().isoformat()
        return ["budget:{%s}:%s" % (day, name) for name in ("all", feature)]

    def reserve(self, feature: str, amount: int) -> Hold:
        """Set the highest possible cost aside before the call."""
        keys = self._keys(feature)
        limits = [self.limits["all"], self.limits[feature]]
        full, used = self.script(keys=keys, args=[amount, KEEP, *limits])
        if full:
            self._once(keys[full - 1], "full", used, limits[full - 1])
            raise OverBudget(keys[full - 1])
        if used >= limits[0] * 0.8:
            self._once(keys[0], "80%", used, limits[0])
        return Hold(tuple(keys), amount)

    def settle(self, hold: Hold, real: int) -> None:
        """Replace the reserved amount with the real one, on the day it was reserved."""
        with self.redis.pipeline() as pipe:
            for key in hold.keys:
                pipe.incrby(key, real - hold.amount)
            pipe.execute()

    def used(self, name: str = "all") -> int:
        return int(self.redis.get(self._keys(name)[-1]) or 0)

    def _once(self, key: str, what: str, used: int, limit: int) -> None:
        """One alert a day, not one for every blocked call."""
        if self.redis.set(f"{key}:alert:{what}", 1, nx=True, ex=KEEP):
            self.alert(f"{key} {what}: used {used} of {limit} micro-dollars")
