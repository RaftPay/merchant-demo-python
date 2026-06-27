"""
RaftPay 商户 API 客户端

支持接口:
  1. 代收订单创建  POST /order/api/merchant/v1/order/pay
  2. 代付订单创建  POST /order/api/merchant/v1/order/payout
  3. 订单状态查询  GET  /order/api/merchant/v1/order/status
  4. 余额查询      GET  /order/api/merchant/v1/account/balance

Python 3.6+ 兼容，HTTP 使用 urllib.request（stdlib）
"""

import json
import time

from raftpay_crypto import encrypt_with_private_key

try:
    from urllib.request import Request, urlopen
    from urllib.parse import urlencode
    from urllib.error import URLError, HTTPError
except ImportError:
    raise ImportError('需要 Python 3.6+')


class RaftPayClient(object):
    """RaftPay 商户 API 客户端"""

    def __init__(self, merchant_id, merchant_private_key, api_base_url, timeout=30):
        """
        :param merchant_id:          商户 ID
        :param merchant_private_key: 商户私钥（Base64）
        :param api_base_url:         API 地址
        :param timeout:              请求超时秒数
        """
        self.merchant_id = merchant_id
        self.merchant_private_key = merchant_private_key
        self.api_base_url = api_base_url.rstrip('/')
        self.timeout = timeout

    # ========================================================================
    # 1. 代收订单创建
    # ========================================================================

    def create_deposit(self, params):
        """
        创建代收订单

        :param params: 业务参数 dict:
            - merchantOrderNo string 必填 商户订单号（最大60字符）
            - amount          string 必填 金额，如 "100" 或 "100.00"
            - notifyUrl       string 必填 回调地址（最大150字符）
            - currency        string 必填 固定 PKR
            - payType         string 必填 EASYPAISA 或 JAZZCASH
            - description     string 选填 订单描述
            - payerMobile     string 必填 格式 03xxxxxxxxx
            - returnUrl       string 选填 支付完成后跳转地址
            - directMode      number 选填 0=收银台模式，1=直连模式（推荐）
        :return: API 响应 dict
        """
        url = self.api_base_url + '/order/api/merchant/v1/order/pay'
        return self._post_encrypted(url, params)

    # ========================================================================
    # 2. 代付订单创建
    # ========================================================================

    def create_payout(self, params):
        """
        创建代付订单

        :param params: 业务参数 dict:
            - merchantOrderNo string 必填 商户订单号
            - amount          string 必填 金额
            - notifyUrl       string 必填 回调地址
            - payoutMethod    string 必填 MWALLET 或 IBFT
            - payerMobile     string 必填 格式 03xxxxxxxxx
            - currency        string 选填 固定 PKR
            - payType         string 条件 MWALLET 时必填: EASYPAISA 或 JAZZCASH
            - accountNumber   string 条件 IBFT 时必填
            - accountName     string 条件 IBFT 时必填
            - bankCode        string 条件 IBFT 时必填
            - description     string 选填
        :return: API 响应 dict
        """
        url = self.api_base_url + '/order/api/merchant/v1/order/payout'
        return self._post_encrypted(url, params)

    # ========================================================================
    # 3. 订单状态查询（代收/代付共用）
    # ========================================================================

    def query_order_status(self, merchant_order_no):
        """
        查询订单状态

        :param merchant_order_no: 商户订单号
        :return: API 响应 dict，data.status: 0=待支付 1=处理中 2=成功 3=失败
        """
        url = self.api_base_url + '/order/api/merchant/v1/order/status'
        data = {
            'merchantOrderNo': merchant_order_no,
            'timestamp': int(time.time()),
        }
        return self._get_encrypted(url, data)

    # ========================================================================
    # 4. 余额查询
    # ========================================================================

    def query_balance(self):
        """
        查询商户余额

        :return: API 响应 dict，data 包含 availableMoney, frozenMoney, unsettledMoney
        """
        url = self.api_base_url + '/order/api/merchant/v1/account/balance'
        data = {
            'timestamp': int(time.time()),
        }
        return self._get_encrypted(url, data)

    # ========================================================================
    # 内部方法
    # ========================================================================

    def _post_encrypted(self, url, biz_data):
        """POST 请求（加密业务数据）"""
        encrypted_data = encrypt_with_private_key(
            json.dumps(biz_data, ensure_ascii=False),
            self.merchant_private_key
        )

        request_body = {
            'merchantId': self.merchant_id,
            'data': encrypted_data,
            'timestamp': int(time.time()),
        }

        return self._http_post(url, request_body)

    def _get_encrypted(self, url, biz_data):
        """GET 请求（加密业务数据作为 query 参数）"""
        encrypted_data = encrypt_with_private_key(
            json.dumps(biz_data, ensure_ascii=False),
            self.merchant_private_key
        )

        params = {
            'merchantId': self.merchant_id,
            'data': encrypted_data,
        }

        query_string = urlencode(params)
        return self._http_get(url + '?' + query_string)

    def _http_post(self, url, body):
        """发送 POST 请求"""
        data = json.dumps(body).encode('utf-8')
        req = Request(url, data=data, method='POST')
        req.add_header('Content-Type', 'application/json; charset=utf-8')
        req.add_header('User-Agent', 'RaftPay-SDK-Python/1.0')

        try:
            resp = urlopen(req, timeout=self.timeout)
            resp_body = resp.read().decode('utf-8')
        except HTTPError as e:
            resp_body = e.read().decode('utf-8')
            raise RuntimeError('HTTP 请求失败: HTTP %d, 响应: %s' % (e.code, resp_body))
        except URLError as e:
            raise RuntimeError('HTTP 请求失败: %s' % str(e.reason))

        try:
            return json.loads(resp_body)
        except (ValueError, TypeError):
            raise RuntimeError('JSON 解析失败, 响应: %s' % resp_body)

    def _http_get(self, url):
        """发送 GET 请求"""
        req = Request(url, method='GET')
        req.add_header('User-Agent', 'RaftPay-SDK-Python/1.0')

        try:
            resp = urlopen(req, timeout=self.timeout)
            resp_body = resp.read().decode('utf-8')
        except HTTPError as e:
            resp_body = e.read().decode('utf-8')
            raise RuntimeError('HTTP 请求失败: HTTP %d, 响应: %s' % (e.code, resp_body))
        except URLError as e:
            raise RuntimeError('HTTP 请求失败: %s' % str(e.reason))

        try:
            return json.loads(resp_body)
        except (ValueError, TypeError):
            raise RuntimeError('JSON 解析失败, 响应: %s' % resp_body)
