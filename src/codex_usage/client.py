"""urllib-based client helpers for Codex usage endpoints."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from os import PathLike
from typing import Any, Dict, Mapping, Optional, Union
from urllib import request as urllib_request

from codex_usage.auth import UsageAuth, get_usage_auth
from codex_usage.limits import extract_usage_limits


PathInput = Union[str, PathLike[str]]


CHATGPT_USAGE_URL = "https://chatgpt.com/backend-api/wham/usage"
CHATGPT_USAGE_PATH = "/backend-api/wham/usage"

USER_AGENTS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.156 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.156 Safari/537.36 Edg/149.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:152.0) "
    "Gecko/20100101 Firefox/152.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_5_0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.156 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 15.5; rv:152.0) "
    "Gecko/20100101 Firefox/152.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_5) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/26.0 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.155 Safari/537.36",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:152.0) "
    "Gecko/20100101 Firefox/152.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.156 Safari/537.36 Edg/149.0.0.0",
    "Mozilla/5.0 (Linux; Android 16; Pixel 10) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.159 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 15; Pixel 9 Pro) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.159 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 15; SM-S938B) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.159 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 15; SM-S938U) AppleWebKit/537.36 "
    "(KHTML, like Gecko) SamsungBrowser/29.0 Chrome/149.0.7827.159 Mobile "
    "Safari/537.36",
    "Mozilla/5.0 (Linux; Android 15; OnePlus13) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.159 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 15; Xiaomi 15) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.159 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 "
    "Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/149.0.7827.156 "
    "Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) FxiOS/152.0 "
    "Mobile/15E148 Safari/605.1.15",
    "Mozilla/5.0 (iPad; CPU OS 26_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPad; CPU OS 26_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) CriOS/149.0.7827.156 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.156 Safari/537.36 OPR/121.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_5_0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.156 Safari/537.36 OPR/121.0.0.0",
    "Mozilla/5.0 (Linux; Android 15; Pixel Tablet) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.159 Safari/537.36",
    "Mozilla/5.0 (X11; CrOS x86_64 16093.60.0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.7827.156 Safari/537.36",
)

DEFAULT_USAGE_HEADERS: Dict[str, str] = {
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
    "Oai-Language": "zh-CN",
    "Pragma": "no-cache",
    "Referer": "https://chatgpt.com/codex/cloud/settings/analytics",
    "X-Openai-Target-Path": CHATGPT_USAGE_PATH,
    "X-Openai-Target-Route": CHATGPT_USAGE_PATH,
}


class RequestHeaderValidator:
    """Placeholder for request header validation rules."""

    pass


def random_user_agent() -> str:
    """Return a random user-agent string from the built-in pool."""

    return random.choice(USER_AGENTS)


def build_usage_headers(
    auth: Optional[UsageAuth] = None,
    extra_headers: Optional[Mapping[str, str]] = None,
    user_agent: Optional[str] = None,
) -> Dict[str, str]:
    """Build the shared headers needed by the usage request.

    Args:
        auth: Explicit access-token or browser-cookie auth configuration.
        extra_headers: Optional headers that override the defaults.
        user_agent: Optional fixed User-Agent value. When omitted, one is
            selected randomly from the built-in pool.

    Returns:
        A new mutable header dictionary for a single request.
    """

    headers = dict(DEFAULT_USAGE_HEADERS)
    headers["User-Agent"] = user_agent or random_user_agent()
    resolved_auth = auth or get_usage_auth()
    if resolved_auth is None:
        raise ValueError("configure usage auth or pass auth explicitly")
    if resolved_auth:
        headers.update(resolved_auth.headers())
    if extra_headers:
        headers.update(extra_headers)
    return headers


@dataclass
class UrllibJsonClient:
    """Small JSON client implemented with Python's standard urllib package."""

    timeout: float = 30.0
    header_validator: RequestHeaderValidator = field(
        default_factory=RequestHeaderValidator
    )

    def get_json(
        self,
        url: str,
        headers: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> Any:
        """Fetch a JSON document with GET and decode it into Python data."""

        request_headers = dict(headers or {})
        self._validate_headers(request_headers)
        req = urllib_request.Request(url, headers=request_headers, method="GET")
        with urllib_request.urlopen(
            req, timeout=self.timeout if timeout is None else timeout
        ) as response:
            body = response.read()
            charset = self._response_charset(response)
        return json.loads(body.decode(charset))

    def _validate_headers(self, headers: Mapping[str, str]) -> None:
        validate = getattr(self.header_validator, "validate", None)
        if callable(validate):
            validate(headers)

    @staticmethod
    def _response_charset(response: Any) -> str:
        response_headers = getattr(response, "headers", None)
        if response_headers and hasattr(response_headers, "get_content_charset"):
            return response_headers.get_content_charset("utf-8") or "utf-8"
        return "utf-8"


@dataclass
class ChatGPTUsageClient:
    """Client for the ChatGPT usage endpoint."""

    auth: Optional[UsageAuth] = None
    url: str = CHATGPT_USAGE_URL
    json_client: UrllibJsonClient = field(default_factory=UrllibJsonClient)

    @classmethod
    def from_access_token(
        cls,
        access_token: str,
        account_id: Optional[str] = None,
        **kwargs: Any,
    ) -> "ChatGPTUsageClient":
        """Create a client authenticated with a ChatGPT access token."""

        return cls(auth=UsageAuth.from_access_token(access_token, account_id), **kwargs)

    @classmethod
    def from_cookie(cls, cookie: str, **kwargs: Any) -> "ChatGPTUsageClient":
        """Create a client authenticated with a full browser Cookie header."""

        return cls(auth=UsageAuth.from_cookie(cookie), **kwargs)

    @classmethod
    def from_codex_auth(
        cls,
        path: Optional[PathInput] = None,
        **kwargs: Any,
    ) -> "ChatGPTUsageClient":
        """Create a client from the local Codex CLI auth.json file."""

        return cls(auth=UsageAuth.from_codex_auth_file(path), **kwargs)

    def fetch_usage(
        self,
        auth: Optional[UsageAuth] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
        user_agent: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> Any:
        """Fetch usage information from the ChatGPT usage endpoint."""

        headers = build_usage_headers(
            auth=auth or self.auth,
            extra_headers=extra_headers,
            user_agent=user_agent,
        )
        return self.json_client.get_json(self.url, headers=headers, timeout=timeout)

    def fetch_usage_limits(
        self,
        auth: Optional[UsageAuth] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
        user_agent: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Fetch usage information and return a JSON-serializable limit summary."""

        usage = self.fetch_usage(
            auth=auth,
            extra_headers=extra_headers,
            user_agent=user_agent,
            timeout=timeout,
        )
        return extract_usage_limits(usage)


def fetch_usage(
    auth: Optional[UsageAuth] = None,
    extra_headers: Optional[Mapping[str, str]] = None,
    user_agent: Optional[str] = None,
    timeout: Optional[float] = None,
) -> Any:
    """Convenience wrapper around :class:`ChatGPTUsageClient`."""

    return ChatGPTUsageClient().fetch_usage(
        auth=auth,
        extra_headers=extra_headers,
        user_agent=user_agent,
        timeout=timeout,
    )


def fetch_usage_limits(
    auth: Optional[UsageAuth] = None,
    extra_headers: Optional[Mapping[str, str]] = None,
    user_agent: Optional[str] = None,
    timeout: Optional[float] = None,
) -> Dict[str, Any]:
    """Fetch usage information and return selected limit fields as JSON data."""

    return ChatGPTUsageClient().fetch_usage_limits(
        auth=auth,
        extra_headers=extra_headers,
        user_agent=user_agent,
        timeout=timeout,
    )
