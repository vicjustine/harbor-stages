"""Resolve the dispatch settings for one deployment target.

Settings arrive from three places and the precedence matters:

1. the defaults in this module
2. the stage file in `config/<stage>.json`
3. the environment, which wins

A stage that resolves with a placeholder host is refused rather than
deployed, because a dispatcher pointed at a placeholder silently drops
every message it is given.
"""

import json
import os
import pathlib

DEFAULTS = {
    "dispatch_host": "",
    "queue_depth": 64,
    "retry_seconds": 30,
    "dry_run": True,
}

PLACEHOLDERS = {"", "changeme", "unset", "example.invalid"}

CONFIG_DIR = pathlib.Path(__file__).resolve().parents[2] / "config"


class Misconfigured(Exception):
    """Settings that must not be deployed, with the reason."""


def _coerce(key, value):
    want = type(DEFAULTS[key])
    if want is bool:
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"1", "true", "yes", "on"}
    if want is int:
        return int(value)
    return str(value).strip()


def load_stage(stage, config_dir=None):
    """Read the stage file, or raise Misconfigured if it is absent."""
    directory = pathlib.Path(config_dir) if config_dir else CONFIG_DIR
    path = directory / f"{stage}.json"
    if not path.exists():
        raise Misconfigured(f"no configuration for stage {stage}")
    return json.loads(path.read_text())


def resolve(stage, env=None, config_dir=None):
    """Merge defaults, the stage file and the environment, in that order."""
    env = os.environ if env is None else env
    settings = dict(DEFAULTS)

    for key, value in load_stage(stage, config_dir).items():
        if key not in DEFAULTS:
            raise Misconfigured(f"unknown setting {key} in stage {stage}")
        settings[key] = _coerce(key, value)

    for key in DEFAULTS:
        var = f"HARBOR_{key.upper()}"
        value = env.get(var)
        # An unset CI variable arrives as an empty string rather than being
        # absent, so presence alone is not enough to treat it as supplied.
        if value is None or str(value).strip() == "":
            continue
        settings[key] = _coerce(key, value)

    settings["stage"] = stage
    return settings


def check(settings):
    """Raise Misconfigured unless these settings are safe to deploy."""
    host = settings.get("dispatch_host", "")
    if host in PLACEHOLDERS:
        raise Misconfigured(f"dispatch_host is a placeholder: {host!r}")
    if not settings.get("dry_run") and settings.get("queue_depth", 0) < 16:
        raise Misconfigured("queue_depth below 16 is unsafe outside dry run")
    if settings.get("retry_seconds", 0) <= 0:
        raise Misconfigured("retry_seconds must be positive")
    return True


def describe(settings):
    """One line per setting, sorted, for a deployment log."""
    return "\n".join(f"{k}={settings[k]}" for k in sorted(settings))
