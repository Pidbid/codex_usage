# codex_usage

`codex_usage` fetches ChatGPT Codex usage information with Python's standard
`urllib` package.

Current version: `v0.0.1`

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

`fetch_usage_limits()` strictly parses the same
`rate_limit.primary_window` and `rate_limit.secondary_window` schema used by
CodexBar, returning JSON-serializable data:

```python
{
    "plan_type": "pro",
    "five_hour_limit": {
        "used_percent": 12,
        "limit_window_seconds": 18000,
        "reset_at": 1700003600,
        "reset_at_iso": "2023-11-14T23:13:20Z",
    },
    "weekly_limit": {
        "used_percent": 34,
        "limit_window_seconds": 604800,
        "reset_at": 1700604800,
        "reset_at_iso": "2023-11-21T22:13:20Z",
    },
    "weekly_reset_date": "2023-11-21T22:13:20Z",
    "credits_balance": 42.5,
}
```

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
