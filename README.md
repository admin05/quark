# 夸克网盘自动签到

这是一个用于夸克网盘每日自动签到的 Python 脚本。脚本通过移动端接口读取账号成长信息，自动执行每日签到，并输出签到结果。

## 功能

- 支持夸克网盘每日自动签到。
- 支持多账号运行。
- 支持从完整移动端活动 URL 中自动提取 `kps`、`sign`、`vcode` 参数。
- 兼容旧版 `kps`、`sign`、`vcode` 分开填写的环境变量格式。
- 输出网盘总容量、签到累计容量、今日签到状态和连签进度。
- 支持通过 Bark 推送运行结果，适合部署在 Arcadia 定时任务中。

## 文件说明

| 文件 | 说明 |
| --- | --- |
| `checkIn_Quark.py` | 主脚本，负责读取环境变量、执行签到和输出结果。 |
| `requirements.txt` | Python 依赖列表。 |

## 环境要求

- Python 3.8+
- `requests`

安装依赖：

```bash
pip install -r requirements.txt
```

## 配置方式

脚本通过环境变量 `COOKIE_QUARK` 读取账号参数。

### 推荐格式

抓包获取夸克移动端活动 URL 后，按下面格式填写：

```bash
export COOKIE_QUARK='user=账号备注; url=https://drive-m.quark.cn/1/clouddrive/act/growth/reward?...&kps=xxx&sign=xxx&vcode=xxx;'
```

### 旧版兼容格式

```bash
export COOKIE_QUARK='user=账号备注; kps=xxx; sign=xxx; vcode=xxx;'
```

Arcadia 中也可以直接使用 `&` 分隔：

```bash
COOKIE_QUARK=user=账号备注&kps=xxx&sign=xxx&vcode=xxx
```

### 多账号

多个账号可以用换行或 `&&` 分隔：

```bash
export COOKIE_QUARK='user=账号1; url=https://drive-m.quark.cn/1/clouddrive/act/growth/reward?...&kps=xxx&sign=xxx&vcode=xxx;
user=账号2; url=https://drive-m.quark.cn/1/clouddrive/act/growth/reward?...&kps=yyy&sign=yyy&vcode=yyy;'
```

或：

```bash
export COOKIE_QUARK='user=账号1; kps=xxx; sign=xxx; vcode=xxx;&&user=账号2; kps=yyy; sign=yyy; vcode=yyy;'
```

## 参数获取

1. 在手机端打开抓包工具。
2. 进入夸克网盘相关活动或抽奖页面。
3. 找到类似下面的请求：

```text
https://drive-m.quark.cn/1/clouddrive/act/growth/reward
```

4. 复制完整 URL，确认查询参数中包含 `kps`、`sign`、`vcode`。
5. 将完整 URL 按推荐格式写入 `COOKIE_QUARK`。

## 运行

```bash
python3 checkIn_Quark.py
```

建议配合 cron、青龙面板、Arcadia 或其他定时任务平台每天定时运行。

脚本头部给出的默认定时示例为：

```cron
0 9 * * *
```

## 通知

脚本内置 Bark 推送支持，通过环境变量 `BARK` 读取 Bark key。

Arcadia 环境变量示例：

```bash
BARK=你的BarkKey
```

也可以填写完整 Bark 基础地址：

```bash
BARK=https://api.day.app/你的BarkKey
```

如果未配置 `BARK`，脚本会跳过推送并在日志中提示，不影响签到主流程。

## 常见问题

### 获取成长信息失败

脚本会在失败日志后输出夸克接口返回的 `code`、`message` 或 `msg`。常见原因包括：

- `COOKIE_QUARK` 缺少 `kps`、`sign` 或 `vcode`。
- 抓包参数已经过期，需要重新获取完整活动 URL。
- 环境变量中多账号分隔格式不正确。
- 夸克接口临时变更或网络访问失败。

## 安全提醒

- `COOKIE_QUARK` 中的 `kps`、`sign`、`vcode` 属于敏感登录参数，请只保存在本地环境变量或定时任务平台的安全变量中。
- 不要把真实账号参数提交到 Git 仓库。
- 参数有效期取决于夸克接口策略，失效后需要重新抓包更新。

## 致谢

脚本注释中注明，早期版本受 [Cp0204/quark-auto-save](https://github.com/Cp0204/quark-auto-save) 启发改编。
