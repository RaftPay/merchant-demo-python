# RaftPay Python 商户接入 Demo

Python 3.6+ 兼容，仅需 `pycryptodome` 依赖。

## 快速开始

```bash
# 1. 复制配置文件并填入真实凭证
cp config_example.py config.py

# 2. 安装依赖
pip install pycryptodome

# 3. 运行示例（调用全部接口）
python example.py
```

## 文件说明

| 文件 | 说明 |
|------|------|
| `config_example.py` | 配置模板，复制为 `config.py` 使用 |
| `raftpay_crypto.py` | RSA 加解密工具模块，可直接复制到你的项目 |
| `raftpay_client.py` | API 客户端，封装了 4 个接口调用 |
| `callback.py` | 回调通知接收端，部署到可被外网访问的地址 |
| `example.py` | 全部接口调用示例 |
| `bootstrap.sh` | 环境检查与初始化脚本 |
| `requirements.txt` | Python 依赖清单 |

## 接口清单

| # | 接口 | 方法 |
|---|------|------|
| 1 | 代收订单创建（推荐直连） | `client.create_deposit(params)` + `directMode=1` |
| 2 | 代收订单创建（收银台模式，可选） | `client.create_deposit(params)` + `directMode=0` |
| 3 | 代付订单创建 | `client.create_payout(params)` |
| 4 | 订单状态查询 | `client.query_order_status(merchant_order_no)` |
| 5 | 余额查询 | `client.query_balance()` |
| 6 | 回调通知处理 | 运行 `callback.py` |

## 集成到你的项目

只需复制 `raftpay_crypto.py` 和 `raftpay_client.py` 两个文件即可。

```python
from raftpay_crypto import encrypt_with_private_key, decrypt_with_public_key
from raftpay_client import RaftPayClient

client = RaftPayClient('商户ID', '商户私钥Base64', 'https://api_server.raftpay')

# 创建代收
result = client.create_deposit({
    'merchantOrderNo': 'YOUR_ORDER_NO',
    'amount':          '100',
    'currency':        'PKR',
    'payType':         'JAZZCASH',
    'payerMobile':     '03001234567',
    'notifyUrl':       'https://your-domain.com/callback',
    'directMode':      1,
})

# 查询余额
result = client.query_balance()
```

## 回调配置

运行回调服务：

```bash
python callback.py
```

服务默认监听 `config.py` 中配置的端口（默认 8080）。确保外网可访问，并在创建订单时传入该 URL 作为 `notifyUrl`。

回调重试机制：如未返回 `success`，平台将按 30s、1m、4m、10m、30m、1h、2h、6h、15h、24h 间隔重试，共 10 次。
