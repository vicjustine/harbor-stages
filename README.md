# harbor

Dispatch configuration service. Resolves the settings for one deployment
stage and refuses to deploy settings that would silently drop messages.

## Layout

| Path | What it is |
|---|---|
| `src/harbor/settings.py` | `resolve`, `check`, `describe` |
| `config/staging.json` | the staging stage file |
| `config/production.json` | the production stage file |
| `tests/test_settings.py` | 10 tests |

## Precedence

Settings come from three places, and later wins:

1. `DEFAULTS` in `settings.py`
2. `config/<stage>.json`
3. the environment, as `HARBOR_<SETTING>`

So `HARBOR_QUEUE_DEPTH=128` beats whatever the stage file says.

## The refusal

`check()` refuses a placeholder `dispatch_host`. `config/production.json`
ships with `"unset"` on purpose: production is not deployable until a real
host is supplied from outside the file.

```
REFUSED: dispatch_host is a placeholder: 'unset'
```

## Running the suite

```
pip install pytest -e .
pytest -q
```

Expected: `10 passed`.
