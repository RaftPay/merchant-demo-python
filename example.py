"""
RaftPay 全部接口调用示例

使用方法:
  1. 复制 config_example.py 为 config.py 并填入真实凭证
  2. pip install pycryptodome
  3. python example.py
"""

from __future__ import print_function

import sys
import time
import uuid

from config import CONFIG
from raftpay_client import RaftPayClient

# ============================================================
# 加载配置
# ============================================================
client = RaftPayClient(
    CONFIG['merchantId'],
    CONFIG['merchantPrivateKey'],
    CONFIG['apiBaseUrl']
)

statusMap = {0: '待支付', 1: '处理中', 2: '成功', 3: '失败'}

# ============================================================
# 1. 查询余额
# ============================================================
print('========== 1. 查询余额 ==========')
try:
    result = client.query_balance()
    if result.get('result') == 0:
        data = result['data']
        print('可用余额: %s PKR' % data['availableMoney'])
        print('冻结金额: %s PKR' % data['frozenMoney'])
        print('未结算:   %s PKR' % data['unsettledMoney'])
    else:
        print('查询失败: %s' % result.get('message', ''))
except Exception as e:
    print('异常: %s' % str(e))
print()

# ============================================================
# 2. 创建代收订单
# ============================================================
print('========== 2. 创建代收订单 ==========')
deposit_order_no = 'DEP%d%s' % (int(time.time()), uuid.uuid4().hex[:8])
try:
    result = client.create_deposit({
        'merchantOrderNo': deposit_order_no,
        'amount':          '100',
        'currency':        'PKR',
        'payType':         'JAZZCASH',
        'notifyUrl':       CONFIG['notifyUrl'],
        'returnUrl':       CONFIG.get('returnUrl', ''),
        'description':     'Test deposit',
        'payerMobile':     '03001234567',
        'payerEmail':      'test@example.com',
        'payerName':       'Test User',
        'customerIp':      '1.2.3.4',
    })
    if result.get('result') == 0:
        data = result['data']
        print('订单创建成功!')
        print('平台订单号: %s' % data['orderId'])
        print('商户订单号: %s' % data['merchantOrderNo'])
        print('收银台链接: %s' % data['payUrl'])
        status_text = statusMap.get(data['status'], '未知')
        print('订单状态:   %s (%s)' % (data['status'], status_text))
    else:
        print('创建失败: %s (code: %s)' % (result.get('message', ''), result.get('result', '')))
except Exception as e:
    print('异常: %s' % str(e))
print()

# ============================================================
# 2b. 创建代收订单（直连模式）
# ============================================================
print('========== 2b. 创建代收订单（直连模式） ==========')
direct_deposit_order_no = 'DEP%d%sD' % (int(time.time()), uuid.uuid4().hex[:8])
try:
    result = client.create_deposit({
        'merchantOrderNo': direct_deposit_order_no,
        'amount':          '100',
        'currency':        'PKR',
        'payType':         'JAZZCASH',
        'notifyUrl':       CONFIG['notifyUrl'],
        'returnUrl':       CONFIG.get('returnUrl', ''),
        'description':     'Test deposit - direct mode',
        'payerMobile':     '03001234567',
        'payerEmail':      'test@example.com',
        'payerName':       'Test User',
        'customerIp':      '1.2.3.4',
        'directMode':      1,
    })
    if result.get('result') == 0:
        data = result['data']
        print('订单创建成功! (直连模式，无收银台链接)')
        print('平台订单号: %s' % data['orderId'])
        print('商户订单号: %s' % data['merchantOrderNo'])
        status_text = statusMap.get(data['status'], '未知')
        print('订单状态:   %s (%s)' % (data['status'], status_text))
    else:
        print('创建失败: %s (code: %s)' % (result.get('message', ''), result.get('result', '')))
except Exception as e:
    print('异常: %s' % str(e))
print()

# ============================================================
# 4. 创建代付订单（手机钱包 MWALLET）
# ============================================================
print('========== 4. 创建代付订单 (MWALLET) ==========')
payout_order_no = 'WDR%d%s' % (int(time.time()), uuid.uuid4().hex[:8])
try:
    result = client.create_payout({
        'merchantOrderNo': payout_order_no,
        'amount':          '100',
        'currency':        'PKR',
        'payoutMethod':    'MWALLET',
        'payType':         'JAZZCASH',
        'payerMobile':     '03001234567',
        'accountNumber':   '03001234567',
        'accountName':     'Test User',
        'notifyUrl':       CONFIG['notifyUrl'],
        'description':     'Test payout - wallet',
        'customerIp':      '1.2.3.4',
    })
    if result.get('result') == 0:
        data = result['data']
        print('代付订单创建成功!')
        print('平台订单号: %s' % data['orderId'])
        status_text = statusMap.get(data['status'], '未知')
        print('订单状态:   %s (%s)' % (data['status'], status_text))
    else:
        print('创建失败: %s (code: %s)' % (result.get('message', ''), result.get('result', '')))
except Exception as e:
    print('异常: %s' % str(e))
print()

# ============================================================
# 5. 创建代付订单（银行转账 IBFT）
# ============================================================
print('========== 5. 创建代付订单 (IBFT) ==========')
ibft_order_no = 'WDR%d%sB' % (int(time.time()), uuid.uuid4().hex[:8])
try:
    result = client.create_payout({
        'merchantOrderNo': ibft_order_no,
        'amount':          '500',
        'currency':        'PKR',
        'payoutMethod':    'IBFT',
        'payerMobile':     '03001234567',
        'accountNumber':   '1234567890123',
        'accountName':     'Test User',
        'bankCode':        'HBL',
        'notifyUrl':       CONFIG['notifyUrl'],
        'description':     'Test payout - bank transfer',
        'customerIp':      '1.2.3.4',
    })
    if result.get('result') == 0:
        data = result['data']
        print('代付订单创建成功!')
        print('平台订单号: %s' % data['orderId'])
        status_text = statusMap.get(data['status'], '未知')
        print('订单状态:   %s (%s)' % (data['status'], status_text))
    else:
        print('创建失败: %s (code: %s)' % (result.get('message', ''), result.get('result', '')))
except Exception as e:
    print('异常: %s' % str(e))
print()

# ============================================================
# 6. 查询订单状态
# ============================================================
print('========== 6. 查询订单状态 ==========')
try:
    result = client.query_order_status(deposit_order_no)
    if result.get('result') == 0:
        data = result['data']
        status_text = statusMap.get(data['status'], '未知')
        print('商户订单号: %s' % data['merchantOrderNo'])
        print('平台订单号: %s' % data['orderNo'])
        print('订单状态:   %s (%s)' % (data['status'], status_text))
        print('订单金额:   %s %s' % (data['amount'], data['currency']))
    else:
        print('查询失败: %s (code: %s)' % (result.get('message', ''), result.get('result', '')))
except Exception as e:
    print('异常: %s' % str(e))
print()

print('========== 完成 ==========')
print('回调处理请参考 callback.py')
