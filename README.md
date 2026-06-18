# OKX Market Monitor

OKX Market Monitor 是一个 Python 合约行情监控与风控指标项目，面向技术展示和个人量化风控实践。

它关注三件事：

- 持仓、订单和技术信号监控
- 合约账户多空比、资金费率、持仓量变化等衍生品指标
- 多渠道告警和可演示的 dry-run 模式

> 本项目只做市场监控、风险提示和工程展示，不自动下单，不构成投资建议。

![OKX Monitor User Flow](assets/okx-monitor-user-flow.svg)

![OKX Monitor Architecture](assets/okx-monitor-architecture.svg)

## 功能亮点

- **持仓监控**: 监控 OKX 合约持仓跌幅，超过阈值时通知。
- **委托提醒**: 监控未成交委托和订单成交状态。
- **技术信号**: 检测 EMA 金叉/死叉、高点低点结构。
- **衍生品风控指标**:
  - 合约账户多空比
  - 资金费率
  - 持仓量和持仓量变化
- **多渠道通知**: 支持企业微信、钉钉、Server 酱、Qmsg、Gmail。
- **无密钥演示**: `--dry-run` 使用 mock 数据展示完整指标解读。

## 快速体验

### 1. 安装依赖

```bash
git clone https://github.com/wu08130612-ai/okx-market-monitor.git
cd okx-market-monitor
python3 -m pip install -r requirements.txt
```

### 2. 无密钥演示

```bash
python3 main.py --dry-run
```

示例输出：

```text
交易对: BTC-USDT-SWAP
趋势结构: uptrend
账户多空比: 0.66 (多 39.8% / 空 60.2%)
资金费率: -0.0600%
持仓量变化: 4.80% (5m x 12)
风险等级: high
```

### 3. 读取 OKX 公开快照

不需要 API Key：

```bash
python3 main.py --snapshot BTC-USDT-SWAP
```

### 4. 启动完整监控

复制配置模板：

```bash
cp .env.example .env
```

编辑 `.env` 后运行：

```bash
python3 main.py
```

## 配置示例

```env
OKX_API_KEY=
OKX_SECRET=
OKX_PASSPHRASE=

DERIVATIVES_SYMBOLS=BTC-USDT-SWAP,ETH-USDT-SWAP,SOL-USDT-SWAP
DERIVATIVES_PERIOD=5m
DERIVATIVES_HISTORY_POINTS=12

WECHAT_WEBHOOK=
DINGTALK_WEBHOOK=
GMAIL_USER=
GMAIL_APP_PASSWORD=
GMAIL_TO=
```

建议 API 权限：

- 公开快照和 dry-run 不需要 API Key。
- 持仓和订单监控需要 OKX 账户 API。
- 不要开启提现权限。
- 如果只是展示项目，优先使用 dry-run 和公开快照。

## 衍生品指标解读

项目把三个合约指标组合起来做风险观察：

| 指标 | 项目中的用途 | 注意事项 |
| --- | --- | --- |
| 合约账户多空比 | 观察账户结构是否拥挤 | 账户数量不等于仓位大小 |
| 资金费率 | 观察多空持仓成本和拥挤度 | 极端费率更像风险提示，不是单独信号 |
| 持仓量变化 | 观察杠杆参与度是否扩张或收缩 | 必须结合价格趋势和成交活跃度 |

示例规则：

- 空头账户占比超过阈值，且价格结构仍偏上行时，标记 `short_squeeze_watch`。
- 多头账户占比超过阈值，且价格结构偏下行时，标记 `long_liquidation_watch`。
- 资金费率过高或过低时，提示某一侧持仓成本和拥挤风险。
- 持仓量上升时，说明新增资金或杠杆参与度提升；持仓量下降时，可能是减仓或风险收缩。

详细说明见 [docs/indicator-playbook.md](docs/indicator-playbook.md)。

## 项目结构

```text
okx-market-monitor/
  main.py
  config.py
  core/
    okx_client.py
    indicators.py
    pattern_detector.py
    derivatives_metrics.py
  monitors/
    position_monitor.py
    order_monitor.py
    signal_monitor.py
    derivatives_monitor.py
  notifiers/
  docs/
  assets/
  tests/
```

## 常用命令

```bash
# mock 演示
python3 main.py --dry-run

# 真实公开数据快照
python3 main.py --snapshot BTC-USDT-SWAP

# 长运行监控
python3 main.py

# 单元测试
python3 -m unittest discover -s tests

# 语法检查
python3 -m compileall .
```

## 安全边界

- 不自动交易。
- 不提供买卖建议。
- 不承诺收益。
- 不绕过 OKX 风控、验证码或权限限制。
- 告警只作为风险观察，最终决策由用户自己负责。

## Roadmap

- 增加更多指标阈值配置。
- 增加 Markdown/CSV 日报导出。
- 增加本地 Web 面板。
- 增加更多单元测试和 mock 数据。
- 增加 Docker / LaunchAgent 部署示例。
