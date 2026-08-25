import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from typing import Any

from codex_usage import (
    CHATGPT_USAGE_URL,
    ChatGPTUsageClient,
    RequestHeaderValidator,
    UsageAuth,
    UsageAuthConfig,
    USER_AGENTS,
    UrllibJsonClient,
    build_usage_headers,
    clear_usage_auth,
    configure_usage_auth,
    extract_usage_limits,
    fetch_usage_limits,
    random_user_agent,
)
from codex_usage import client as client_module


class FakeHeaders:
    def get_content_charset(self, default: str = "utf-8") -> str:
        return default


class FakeResponse:
    headers = FakeHeaders()

    def __init__(self, payload: Any) -> None:
        self.payload = payload

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestClient(unittest.TestCase):
    def test_user_agent_pool_has_at_least_twenty_values(self) -> None:
        self.assertGreaterEqual(len(USER_AGENTS), 20)
        self.assertEqual(len(USER_AGENTS), len(set(USER_AGENTS)))

    def test_user_agent_pool_does_not_include_known_old_versions(self) -> None:
        joined_user_agents = "\n".join(USER_AGENTS)

        for old_version in (
            "Chrome/130.",
            "Chrome/131.",
            "Firefox/133.",
            "CriOS/131.",
            "FxiOS/133.",
            "Version/18.",
            "SamsungBrowser/27.",
            "149.0.7827.104",
        ):
            self.assertNotIn(old_version, joined_user_agents)

    def test_random_user_agent_returns_value_from_pool(self) -> None:
        self.assertIn(random_user_agent(), USER_AGENTS)

    def tearDown(self) -> None:
        clear_usage_auth()

    def test_build_usage_headers_uses_access_token_auth(self) -> None:
        headers = build_usage_headers(
            auth=UsageAuth.from_access_token(
                "fake-token",
                account_id="account-id",
            ),
            user_agent="test-agent",
        )

        self.assertEqual(headers["Authorization"], "Bearer fake-token")
        self.assertEqual(headers["ChatGPT-Account-Id"], "account-id")
        self.assertEqual(headers["User-Agent"], "test-agent")
        self.assertEqual(headers["Accept-Language"], "en-US,en;q=0.9")
        self.assertNotIn("X-Openai-Target-Path", headers)
        self.assertNotIn("X-Openai-Target-Route", headers)

    def test_build_usage_headers_uses_cookie_auth(self) -> None:
        headers = build_usage_headers(
            auth=UsageAuth.from_cookie("session=fake-cookie"),
            user_agent="test-agent",
        )

        self.assertEqual(headers["Cookie"], "session=fake-cookie")
        self.assertNotIn("Authorization", headers)

    def test_legacy_usage_auth_config_alias_still_works(self) -> None:
        headers = build_usage_headers(
            auth=UsageAuthConfig.cookie_auth("session=fake-cookie"),
            user_agent="test-agent",
        )

        self.assertEqual(headers["Cookie"], "session=fake-cookie")

    def test_usage_auth_from_codex_auth_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            auth_path = Path(tmpdir) / "auth.json"
            auth_path.write_text(
                json.dumps(
                    {
                        "auth_mode": "chatgpt",
                        "tokens": {
                            "access_token": "file-access-token",
                            "account_id": "file-account-id",
                        },
                    }
                ),
                encoding="utf-8",
            )

            auth = UsageAuth.from_codex_auth_file(auth_path)

        self.assertEqual(auth.access_token, "file-access-token")
        self.assertEqual(auth.account_id, "file-account-id")
        self.assertIsNone(auth.cookie)

    def test_configure_usage_auth_sets_default_auth(self) -> None:
        configure_usage_auth(access_token="configured-token", account_id="account-id")

        headers = build_usage_headers(user_agent="test-agent")

        self.assertEqual(headers["Authorization"], "Bearer configured-token")
        self.assertEqual(headers["ChatGPT-Account-Id"], "account-id")

    def test_usage_auth_requires_exactly_one_auth_mode(self) -> None:
        with self.assertRaises(ValueError):
            UsageAuth().headers()
        with self.assertRaises(ValueError):
            UsageAuth(access_token="token", cookie="cookie").headers()
        with self.assertRaises(ValueError):
            configure_usage_auth(account_id="account-id")

    def test_usage_auth_from_codex_auth_file_requires_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            auth_path = Path(tmpdir) / "auth.json"
            auth_path.write_text(json.dumps({"tokens": {}}), encoding="utf-8")

            with self.assertRaises(ValueError):
                UsageAuth.from_codex_auth_file(auth_path)

    def test_build_usage_headers_can_override_user_agent_with_extra_headers(
        self,
    ) -> None:
        headers = build_usage_headers(
            auth=UsageAuth.from_cookie("session=fake-cookie"),
            user_agent="test-agent",
            extra_headers={"User-Agent": "override-agent"},
        )

        self.assertEqual(headers["User-Agent"], "override-agent")

    def test_build_usage_headers_requires_auth_configuration(self) -> None:
        with self.assertRaises(ValueError):
            build_usage_headers(user_agent="test-agent")

    def test_request_header_validator_is_empty_placeholder(self) -> None:
        self.assertEqual(RequestHeaderValidator().__dict__, {})

    def test_urllib_json_client_get_json_uses_get_request(self) -> None:
        captured = {}
        payload = {"plan_type": "pro", "rate_limit": {"allowed": True}}

        def fake_urlopen(req: Any, timeout: float) -> FakeResponse:
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["authorization"] = req.get_header("Authorization")
            captured["timeout"] = timeout
            return FakeResponse(payload)

        with patch.object(client_module.urllib_request, "urlopen", fake_urlopen):
            result = UrllibJsonClient(timeout=12).get_json(
                CHATGPT_USAGE_URL,
                headers={"Authorization": "Bearer fake-token"},
            )

        self.assertEqual(result, payload)
        self.assertEqual(
            captured,
            {
                "url": CHATGPT_USAGE_URL,
                "method": "GET",
                "authorization": "Bearer fake-token",
                "timeout": 12,
            },
        )

    def test_chatgpt_usage_client_from_access_token_uses_client_auth(self) -> None:
        captured = {}
        payload = {"plan_type": "pro", "rate_limit": {}}

        def fake_urlopen(req: Any, timeout: float) -> FakeResponse:
            captured["authorization"] = req.get_header("Authorization")
            captured["account_id"] = req.get_header("Chatgpt-account-id")
            return FakeResponse(payload)

        client = ChatGPTUsageClient.from_access_token(
            "fake-token",
            account_id="account-id",
        )
        with patch.object(client_module.urllib_request, "urlopen", fake_urlopen):
            result = client.fetch_usage(user_agent="test-agent")

        self.assertEqual(result, payload)
        self.assertEqual(
            captured,
            {
                "authorization": "Bearer fake-token",
                "account_id": "account-id",
            },
        )

    def test_chatgpt_usage_client_from_cookie_uses_client_auth(self) -> None:
        payload = {
            "plan_type": "pro",
            "rate_limit": {
                "primary_window": {
                    "used_percent": 1,
                    "reset_at": 1700000000,
                    "limit_window_seconds": 18000,
                }
            },
        }

        def fake_urlopen(req: Any, timeout: float) -> FakeResponse:
            self.assertEqual(req.get_header("Cookie"), "session=fake-cookie")
            return FakeResponse(payload)

        client = ChatGPTUsageClient.from_cookie("session=fake-cookie")
        with patch.object(client_module.urllib_request, "urlopen", fake_urlopen):
            result = client.fetch_usage_limits(user_agent="test-agent")

        self.assertEqual(result["five_hour_limit"]["used_percent"], 1)
        self.assertIsNone(result["weekly_limit"])

    def test_chatgpt_usage_client_from_codex_auth_uses_file_auth(self) -> None:
        captured = {}
        payload = {"plan_type": "pro", "rate_limit": {}}

        with tempfile.TemporaryDirectory() as tmpdir:
            auth_path = Path(tmpdir) / "auth.json"
            auth_path.write_text(
                json.dumps(
                    {
                        "tokens": {
                            "access_token": "file-access-token",
                            "account_id": "file-account-id",
                        }
                    }
                ),
                encoding="utf-8",
            )

            def fake_urlopen(req: Any, timeout: float) -> FakeResponse:
                captured["authorization"] = req.get_header("Authorization")
                captured["account_id"] = req.get_header("Chatgpt-account-id")
                return FakeResponse(payload)

            client = ChatGPTUsageClient.from_codex_auth(auth_path)
            with patch.object(client_module.urllib_request, "urlopen", fake_urlopen):
                result = client.fetch_usage(user_agent="test-agent")

        self.assertEqual(result, payload)
        self.assertEqual(
            captured,
            {
                "authorization": "Bearer file-access-token",
                "account_id": "file-account-id",
            },
        )

    def test_chatgpt_usage_client_fetch_usage(self) -> None:
        captured = {}
        payload = {"credits": {"has_credits": False}}

        def fake_urlopen(req: Any, timeout: float) -> FakeResponse:
            captured["url"] = req.full_url
            captured["authorization"] = req.get_header("Authorization")
            captured["account_id"] = req.get_header("Chatgpt-account-id")
            captured["target_path"] = req.get_header("X-openai-target-path")
            return FakeResponse(payload)

        with patch.object(client_module.urllib_request, "urlopen", fake_urlopen):
            result = ChatGPTUsageClient().fetch_usage(
                auth=UsageAuthConfig.access_token_auth(
                    "fake-token",
                    account_id="account-id",
                ),
                user_agent="test-agent",
            )

        self.assertEqual(result, payload)
        self.assertEqual(
            captured,
            {
                "url": CHATGPT_USAGE_URL,
                "authorization": "Bearer fake-token",
                "account_id": "account-id",
                "target_path": None,
            },
        )

    def test_extract_usage_limits_from_codexbar_response_schema(self) -> None:
        payload = {
            "plan_type": "pro",
            "rate_limit": {
                "primary_window": {
                    "used_percent": 12,
                    "reset_at": 1700003600,
                    "limit_window_seconds": 18000,
                },
                "secondary_window": {
                    "used_percent": 34,
                    "reset_at": 1700604800,
                    "limit_window_seconds": 604800,
                },
            },
            "credits": {
                "has_credits": True,
                "unlimited": False,
                "balance": "42.5",
            },
        }

        self.assertEqual(
            extract_usage_limits(payload),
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
            },
        )

    def test_extract_usage_limits_supports_current_usage_schema(self) -> None:
        payload = {
            "plan_type": "pro",
            "rate_limit": {
                "allowed": True,
                "limit_reached": False,
                "primary_window": {
                    "used_percent": 12.5,
                    "reset_after_seconds": 432000,
                    "reset_at": 1788138574,
                    "limit_window_seconds": 604800,
                },
                "secondary_window": None,
            },
            "additional_rate_limits": [
                {
                    "limit_name": "GPT-5.3-Codex-Spark",
                    "metered_feature": "codex_bengalfox",
                    "rate_limit": {
                        "allowed": True,
                        "limit_reached": False,
                        "primary_window": {
                            "used_percent": 0,
                            "reset_after_seconds": 18000,
                            "reset_at": 1787654709,
                            "limit_window_seconds": 18000,
                        },
                        "secondary_window": {
                            "used_percent": 0,
                            "reset_after_seconds": 604800,
                            "reset_at": 1788241509,
                            "limit_window_seconds": 604800,
                        },
                    },
                }
            ],
            "code_review_rate_limit": {
                "allowed": True,
                "limit_reached": False,
                "primary_window": {
                    "used_percent": 7.5,
                    "reset_after_seconds": 86400,
                    "reset_at": 1788241509,
                    "limit_window_seconds": 86400,
                },
                "secondary_window": None,
            },
            "credits": {
                "has_credits": False,
                "unlimited": False,
                "balance": "0",
            },
            "spend_control": {
                "reached": False,
                "individual_limit": None,
            },
            "rate_limit_reached_type": {
                "type": "workspace_member_usage_limit_reached"
            },
            "rate_limit_reset_credits": {"available_count": 1},
        }

        result = extract_usage_limits(payload)

        self.assertIsNone(result["five_hour_limit"])
        self.assertEqual(
            result["weekly_limit"],
            {
                "used_percent": 12.5,
                "limit_window_seconds": 604800,
                "reset_at": 1788138574,
                "reset_at_iso": "2026-08-31T01:09:34Z",
                "reset_after_seconds": 432000,
            },
        )
        self.assertTrue(result["allowed"])
        self.assertFalse(result["limit_reached"])
        self.assertEqual(
            result["additional_rate_limits"],
            [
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
        )
        self.assertEqual(
            result["code_review_rate_limit"],
            {
                "allowed": True,
                "limit_reached": False,
                "primary_window": {
                    "used_percent": 7.5,
                    "limit_window_seconds": 86400,
                    "reset_at": 1788241509,
                    "reset_at_iso": "2026-09-01T05:45:09Z",
                    "reset_after_seconds": 86400,
                },
                "secondary_window": None,
            },
        )
        self.assertEqual(
            result["spend_control"],
            {"reached": False, "individual_limit": None},
        )
        self.assertEqual(
            result["rate_limit_reached_type"],
            "workspace_member_usage_limit_reached",
        )
        self.assertEqual(
            result["rate_limit_reset_credits"],
            {"available_count": 1},
        )

    def test_extract_usage_limits_rejects_non_finite_percentages(self) -> None:
        payload = {
            "rate_limit": {
                "primary_window": {
                    "used_percent": float("nan"),
                    "limit_window_seconds": 18000,
                },
                "secondary_window": {
                    "used_percent": "12.5",
                    "limit_window_seconds": 604800,
                },
            },
            "additional_rate_limits": [
                {
                    "rate_limit": {
                        "primary_window": {"used_percent": "Infinity"},
                        "secondary_window": {
                            "used_percent": float("-inf"),
                        },
                    }
                }
            ],
            "code_review_rate_limit": {
                "primary_window": {"used_percent": 7.5},
                "secondary_window": {"used_percent": "NaN"},
            },
            "spend_control": {
                "individual_limit": {
                    "used_percent": float("inf"),
                    "remaining_percent": "-Infinity",
                }
            },
        }

        result = extract_usage_limits(payload)

        self.assertIsNone(result["five_hour_limit"]["used_percent"])
        self.assertEqual(result["weekly_limit"]["used_percent"], 12.5)
        additional = result["additional_rate_limits"][0]
        self.assertIsNone(additional["primary_window"]["used_percent"])
        self.assertIsNone(additional["secondary_window"]["used_percent"])
        review = result["code_review_rate_limit"]
        self.assertEqual(review["primary_window"]["used_percent"], 7.5)
        self.assertIsNone(review["secondary_window"]["used_percent"])
        individual = result["spend_control"]["individual_limit"]
        self.assertIsNone(individual["used_percent"])
        self.assertIsNone(individual["remaining_percent"])
        json.dumps(result, allow_nan=False)

    def test_extract_usage_limits_preserves_out_of_range_nested_reset_at(
        self,
    ) -> None:
        out_of_range = 10**100
        payload = {
            "additional_rate_limits": [
                {
                    "limit_name": "GPT-5.3-Codex-Spark",
                    "rate_limit": {
                        "primary_window": {
                            "reset_at": out_of_range,
                            "limit_window_seconds": 18000,
                        }
                    },
                }
            ]
        }

        result = extract_usage_limits(payload)

        window = result["additional_rate_limits"][0]["primary_window"]
        self.assertEqual(window["reset_at"], out_of_range)
        self.assertIsNone(window["reset_at_iso"])

    def test_extract_usage_limits_ignores_non_codexbar_shapes(self) -> None:
        payload = {
            "rate_limits": [
                {"window": "5h", "limit": 25, "remaining": 3},
                {
                    "period": "weekly",
                    "quota": 120,
                    "used": 30,
                    "reset_at": "2026-06-24T08:00:00Z",
                },
            ]
        }

        self.assertEqual(
            extract_usage_limits(payload),
            {
                "plan_type": None,
                "five_hour_limit": None,
                "weekly_limit": None,
                "weekly_reset_date": None,
                "credits_balance": None,
            },
        )

    def test_fetch_usage_limits_returns_limit_summary(self) -> None:
        payload = {
            "plan_type": "pro",
            "rate_limit": {
                "primary_window": {
                    "used_percent": 20,
                    "reset_at": 1700003600,
                    "limit_window_seconds": 18000,
                },
                "secondary_window": {
                    "used_percent": 80,
                    "reset_at": 1700604800,
                    "limit_window_seconds": 604800,
                },
            },
        }

        def fake_urlopen(req: Any, timeout: float) -> FakeResponse:
            self.assertEqual(req.get_header("Cookie"), "session=fake-cookie")
            return FakeResponse(payload)

        with patch.object(client_module.urllib_request, "urlopen", fake_urlopen):
            configure_usage_auth(cookie="session=fake-cookie")
            result = fetch_usage_limits(
                user_agent="test-agent",
            )

        self.assertEqual(
            result,
            {
                "plan_type": "pro",
                "five_hour_limit": {
                    "used_percent": 20,
                    "limit_window_seconds": 18000,
                    "reset_at": 1700003600,
                    "reset_at_iso": "2023-11-14T23:13:20Z",
                },
                "weekly_limit": {
                    "used_percent": 80,
                    "limit_window_seconds": 604800,
                    "reset_at": 1700604800,
                    "reset_at_iso": "2023-11-21T22:13:20Z",
                },
                "weekly_reset_date": "2023-11-21T22:13:20Z",
                "credits_balance": None,
            },
        )


if __name__ == "__main__":
    unittest.main()
