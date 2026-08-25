# codex_usage

`codex_usage` fetches ChatGPT Codex usage information with Python's standard
`urllib` package.

Current version: `v0.0.2`

## Usage

The recommended style is to keep authentication on a client instance, then send
requests. Do not commit real access tokens, account ids, or cookies.

### Local Codex auth

If Codex CLI is already logged in on the machine, read `~/.codex/auth.json`
directly. No manual token or cookie input is required.

```python
from codex_usage import ChatGPTUsageClient

client = ChatGPTUsageClient.from_codex_auth()

limits = client.fetch_usage_limits()
print(limits)
```

### Access token auth

`accessToken` can come from the `https://chatgpt.com/api/auth/session`
response. `account_id` maps to `account.id`; it is optional but recommended.

```python
import os

from codex_usage import ChatGPTUsageClient

client = ChatGPTUsageClient.from_access_token(
    access_token=os.environ["CHATGPT_ACCESS_TOKEN"],
    account_id=os.environ.get("CHATGPT_ACCOUNT_ID"),
)

limits = client.fetch_usage_limits()
print(limits)
```

### Cookie auth

For a browser session, pass the full Cookie request header.

```python
import os

from codex_usage import ChatGPTUsageClient

client = ChatGPTUsageClient.from_cookie(os.environ["CHATGPT_COOKIE"])

limits = client.fetch_usage_limits()
print(limits)
```

You can also create the auth configuration explicitly:

```python
from codex_usage import ChatGPTUsageClient, UsageAuth

client = ChatGPTUsageClient(auth=UsageAuth.from_cookie("full Cookie header"))
```

`from_codex_auth()` reads `~/.codex/auth.json` by default. To use a custom path:

```python
client = ChatGPTUsageClient.from_codex_auth("/path/to/auth.json")
```

`fetch_usage_limits()` identifies five-hour and weekly windows from
`limit_window_seconds`; it no longer assumes they always occupy
`primary_window` and `secondary_window`, respectively. The JSON-serializable
summary also preserves current optional fields such as model-specific
`additional_rate_limits`, the separate `code_review_rate_limit`, limit state,
spend control, and available resets:

```python
{
    "plan_type": "pro",
    "five_hour_limit": None,
    "weekly_limit": {
        "used_percent": 12.5,
        "limit_window_seconds": 604800,
        "reset_at": 1788138574,
        "reset_at_iso": "2026-08-31T01:09:34Z",
        "reset_after_seconds": 432000,
    },
    "weekly_reset_date": "2026-08-31T01:09:34Z",
    "credits_balance": 0.0,
    "allowed": True,
    "limit_reached": False,
    "additional_rate_limits": [
        {
            "limit_name": "GPT-5.3-Codex-Spark",
            "metered_feature": "codex_bengalfox",
            "allowed": True,
            "limit_reached": False,
            "primary_window": {
                "used_percent": 0,
                "limit_window_seconds": 18000,
                "reset_at": 1787654709,
                "reset_at_iso": "2026-08-25T10:45:09Z",
                "reset_after_seconds": 18000,
            },
            "secondary_window": {
                "used_percent": 0,
                "limit_window_seconds": 604800,
                "reset_at": 1788241509,
                "reset_at_iso": "2026-09-01T05:45:09Z",
                "reset_after_seconds": 604800,
            },
        }
    ],
    "code_review_rate_limit": None,
    "spend_control": {"reached": False, "individual_limit": None},
    "rate_limit_reached_type": None,
    "rate_limit_reset_credits": {"available_count": 1},
}
```

The new optional keys are included only when the upstream response contains
their corresponding fields.

Use `client.fetch_usage()` when you need the raw endpoint JSON.

The package-level `configure_usage_auth()` and `fetch_usage_limits()` helpers
remain available for compatibility, but global auth state is not recommended
for multi-account or long-running processes.

The client chooses a random User-Agent from the built-in pool for each request.
Pass `user_agent="..."` only when you need a fixed value.

## Development

Install the package in editable mode:

```bash
python -m pip install -e ".[dev]"
```

Run tests:

```bash
python -m pytest
```
