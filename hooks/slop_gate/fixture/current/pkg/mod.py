import os
import sys  # noqa: F401
import json


def unused_local():
    total = 3
    return json.dumps({})


def unused_arg(a, b):
    return a


class Store:
    def get(self, key, default):
        return key


def blind(log):
    try:
        return 1
    except Exception:
        log("failed")


def swallow():
    try:
        return 1
    except:
        pass


def skip_all(items):
    for i in items:
        try:
            print(i)
        except:
            continue


def fallbacks(x, cfg):
    name = getattr(x, "name", None)
    return name, cfg or {}


def probe(x, cfg: dict, key: str):
    if hasattr(x, "name"):
        return isinstance(key, str)
    try:
        return cfg[key]
    except KeyError:
        return None


LONG = 1  # noqa: E501 (kept for the long URL below)
VALUE = int("3")  # type: ignore

# Changed on 2026-11-26.
# Tracked in OBS-412.
# Kyle wrote the first draft.
# ==========
# Claude added this helper.
# This no longer reads the cache.
