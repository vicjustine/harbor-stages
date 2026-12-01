import pytest

from harbor.settings import DEFAULTS, Misconfigured, check, describe, resolve


def test_staging_resolves_from_its_stage_file():
    s = resolve("staging", env={})
    assert s["dispatch_host"] == "dispatch.staging.harbor.invalid"
    assert s["queue_depth"] == 32
    assert s["dry_run"] is True
    assert s["stage"] == "staging"


def test_production_keeps_its_own_values():
    s = resolve("production", env={})
    assert s["queue_depth"] == 256
    assert s["retry_seconds"] == 60
    assert s["dry_run"] is False


def test_environment_overrides_the_stage_file():
    s = resolve("staging", env={"HARBOR_QUEUE_DEPTH": "128"})
    assert s["queue_depth"] == 128


def test_environment_values_are_coerced_to_the_default_type():
    s = resolve("staging", env={"HARBOR_DRY_RUN": "false", "HARBOR_RETRY_SECONDS": "45"})
    assert s["dry_run"] is False
    assert s["retry_seconds"] == 45
    assert isinstance(s["retry_seconds"], int)


def test_unknown_stage_is_refused():
    with pytest.raises(Misconfigured, match="no configuration for stage"):
        resolve("qa", env={})


def test_staging_passes_the_check():
    assert check(resolve("staging", env={})) is True


def test_placeholder_host_is_refused():
    with pytest.raises(Misconfigured, match="placeholder"):
        check(resolve("production", env={}))


def test_production_passes_once_the_host_is_supplied():
    s = resolve("production", env={"HARBOR_DISPATCH_HOST": "dispatch.harbor.invalid"})
    assert check(s) is True


def test_shallow_queue_outside_dry_run_is_refused():
    s = resolve(
        "production",
        env={"HARBOR_DISPATCH_HOST": "dispatch.harbor.invalid", "HARBOR_QUEUE_DEPTH": "8"},
    )
    with pytest.raises(Misconfigured, match="queue_depth below 16"):
        check(s)


def test_describe_is_sorted_and_complete():
    lines = describe(resolve("staging", env={})).splitlines()
    assert lines == sorted(lines)
    assert len(lines) == len(DEFAULTS) + 1


def test_empty_environment_value_does_not_override():
    """An unset CI variable arrives as "" and must not win over the stage file."""
    s = resolve("staging", env={"HARBOR_QUEUE_DEPTH": "", "HARBOR_DISPATCH_HOST": ""})
    assert s["queue_depth"] == 32
    assert s["dispatch_host"] == "dispatch.staging.harbor.invalid"
