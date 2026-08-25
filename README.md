# codex_usage

[English](README_EN.md)

`codex_usage` 使用 Python 标准库 `urllib` 获取 ChatGPT Codex usage 信息。

当前版本：`v0.0.2`

## 使用

推荐使用 client 实例保存认证配置，再发送请求。不要提交真实 access token、
account id 或 cookie。

### 本地 Codex 认证

如果本机已经登录 Codex CLI，可以直接读取 `~/.codex/auth.json`，无需手动传入
token 或 cookie。

```python
from codex_usage import ChatGPTUsageClient

client = ChatGPTUsageClient.from_codex_auth()

limits = client.fetch_usage_limits()
print(limits)
```

### Access token 认证

`accessToken` 可以来自 `https://chatgpt.com/api/auth/session` 返回值；
`account_id` 对应返回里的 `account.id`，可选但建议传入。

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

### Cookie 认证

如果使用浏览器会话，传入完整的 Cookie 请求头。

```python
import os

from codex_usage import ChatGPTUsageClient

client = ChatGPTUsageClient.from_cookie(os.environ["CHATGPT_COOKIE"])

limits = client.fetch_usage_limits()
print(limits)
```

也可以显式创建认证配置对象：

```python
from codex_usage import ChatGPTUsageClient, UsageAuth

client = ChatGPTUsageClient(auth=UsageAuth.from_cookie("完整 Cookie 请求头"))
```

`from_codex_auth()` 默认读取 `~/.codex/auth.json`。如果需要指定路径：

```python
client = ChatGPTUsageClient.from_codex_auth("/path/to/auth.json")
```

`fetch_usage_limits()` 通过 `limit_window_seconds` 识别五小时和每周窗口，不再
假设它们固定出现在 `primary_window` 或 `secondary_window`。新版接口返回的
`additional_rate_limits`（例如 GPT-5.3-Codex-Spark）、独立的
`code_review_rate_limit`、限额状态、消费控制和可用重置次数也会保留在可直接
JSON 序列化的结果中：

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

仅当上游响应包含对应字段时，结果才包含这些新版可选字段。

如需原始接口 JSON，使用 `client.fetch_usage()`。

包级 `configure_usage_auth()`、`fetch_usage_limits()` 仍可用作兼容入口，但不
推荐在多账号或长期运行进程中使用全局认证状态。

客户端会在每次请求时从内置池中随机选择一个 User-Agent。只有在需要固定值
时才传入 `user_agent="..."`。

## 开发

以可编辑模式安装包：

```bash
python -m pip install -e ".[dev]"
```

运行测试：

```bash
python -m pytest
```
