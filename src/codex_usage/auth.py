"""Authentication configuration for Codex usage requests."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from os import PathLike
from typing import Dict, Optional, Union


PathInput = Union[str, PathLike[str]]


@dataclass(frozen=True)
class UsageAuth:
    """Explicit authentication configuration for the usage endpoint."""

    access_token: Optional[str] = None
    account_id: Optional[str] = None
    cookie: Optional[str] = None

    @classmethod
    def access_token_auth(
        cls,
        access_token: str,
        account_id: Optional[str] = None,
    ) -> "UsageAuth":
        """Create Bearer-token authentication with an optional account id."""

        return cls(access_token=access_token, account_id=account_id)

    @classmethod
    def from_access_token(
        cls,
        access_token: str,
        account_id: Optional[str] = None,
    ) -> "UsageAuth":
        """Create Bearer-token authentication with an optional account id."""

        return cls.access_token_auth(access_token, account_id=account_id)

    @classmethod
    def cookie_auth(cls, cookie: str) -> "UsageAuth":
        """Create browser-cookie authentication."""

        return cls(cookie=cookie)

    @classmethod
    def from_cookie(cls, cookie: str) -> "UsageAuth":
        """Create browser-cookie authentication."""

        return cls.cookie_auth(cookie)

    @classmethod
    def from_codex_auth_file(
        cls,
        path: Optional[PathInput] = None,
    ) -> "UsageAuth":
        """Create access-token auth from a Codex CLI auth.json file."""

        data = _load_codex_auth_json(path)
        tokens = data.get("tokens")
        if not isinstance(tokens, dict):
            raise ValueError("Codex auth file is missing tokens")
        access_token = tokens.get("access_token")
        account_id = tokens.get("account_id")
        if not isinstance(access_token, str) or not access_token:
            raise ValueError("Codex auth file is missing tokens.access_token")
        if account_id is not None and not isinstance(account_id, str):
            raise ValueError("Codex auth file has invalid tokens.account_id")
        return cls.from_access_token(access_token, account_id=account_id)

    def headers(self) -> Dict[str, str]:
        """Return HTTP headers for the configured authentication mode."""

        self._validate()
        headers: Dict[str, str] = {}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
            if self.account_id:
                headers["ChatGPT-Account-Id"] = self.account_id
        if self.cookie:
            headers["Cookie"] = self.cookie
        return headers

    def _validate(self) -> None:
        has_access_token = bool(self.access_token)
        has_cookie = bool(self.cookie)
        if has_access_token == has_cookie:
            raise ValueError("configure exactly one auth mode: access_token or cookie")
        if self.account_id and not has_access_token:
            raise ValueError("account_id is only valid with access_token auth")


def _load_codex_auth_json(path: Optional[PathInput]) -> Dict[str, object]:
    auth_path = (
        Path(path).expanduser() if path is not None else _default_codex_auth_path()
    )
    try:
        with auth_path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Codex auth file not found: {auth_path}") from exc
    if not isinstance(data, dict):
        raise ValueError("Codex auth file must contain a JSON object")
    return data


def _default_codex_auth_path() -> Path:
    return Path.home() / ".codex" / "auth.json"


UsageAuthConfig = UsageAuth


_default_auth: Optional[UsageAuth] = None


def configure_usage_auth(
    auth: Optional[UsageAuth] = None,
    *,
    access_token: Optional[str] = None,
    account_id: Optional[str] = None,
    cookie: Optional[str] = None,
) -> None:
    """Configure default authentication used by package-level fetch helpers."""

    global _default_auth
    has_keyword_auth = any(
        value is not None for value in (access_token, account_id, cookie)
    )
    if auth is not None and has_keyword_auth:
        raise ValueError("pass either auth or keyword credentials, not both")
    if auth is None:
        if access_token:
            auth = UsageAuth.from_access_token(access_token, account_id=account_id)
        elif cookie:
            auth = UsageAuth.from_cookie(cookie)
        elif account_id:
            raise ValueError("account_id requires access_token")
        else:
            raise ValueError("missing auth configuration")
    auth.headers()
    _default_auth = auth


def get_usage_auth() -> Optional[UsageAuth]:
    """Return the configured default authentication, if any."""

    return _default_auth


def clear_usage_auth() -> None:
    """Clear the configured default authentication."""

    global _default_auth
    _default_auth = None
