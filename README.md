# codex_usage

[English](README_EN.md)

`codex_usage` 使用 Python 标准库 `urllib` 获取 ChatGPT Codex usage 信息。

当前版本：`v0.0.1`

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

`fetch_usage_limits()` 按 CodexBar 使用的 `rate_limit.primary_window` 和
`rate_limit.secondary_window` schema 严格解析，返回可直接 JSON 序列化的数据：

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
