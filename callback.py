"""
RaftPay 回调通知接收端

部署说明:
  将此脚本运行在可被外网访问的服务器上，并在创建订单时将该 URL 作为 notifyUrl 传入。

回调数据格式:
  POST body: {"data": "Base64编码的RSA加密数据"}
  使用平台公钥解密后得到业务数据 JSON

解密后字段:
  - orderId          string 平台订单号
  - merchantOrderNo  string 商户订单号
  - orderType        string PayIn(代收) 或 PayOut(代付)
  - amount           string 订单金额
  - fee              string 手续费
  - status           number 2=成功, 3=失败
  - payType          string 支付类型
  - currency         string 货币代码
  - processCurrency  string 实际支付货币
  - processAmount    string 实际支付金额
  - merchantCustomize string 自定义字段（原样返回）
  - createTime       number 毫秒时间戳

响应要求:
  HTTP 200，返回 "success" 字符串。否则平台会重试（最多10次，约48小时）。

使用方法:
  python callback.py
"""

from __future__ import print_function

import json
import sys
import logging

try:
    from http.server import HTTPServer, BaseHTTPRequestHandler
except ImportError:
    from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler

from config import CONFIG
from raftpay_crypto import decrypt_with_public_key

# ============================================================
# 日志配置
# ============================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [RaftPay Callback] %(message)s',
)
logger = logging.getLogger(__name__)


class CallbackHandler(BaseHTTPRequestHandler):
    """回调请求处理器"""

    def do_POST(self):
        """处理回调 POST 请求"""
        content_length = int(self.headers.get('Content-Length', 0))
        raw_body = self.rfile.read(content_length).decode('utf-8')

        # ============================================================
        # 1. 解析请求体
        # ============================================================
        try:
            body = json.loads(raw_body)
        except (ValueError, TypeError):
            logger.error('JSON 解析失败: %s', raw_body)
            self._respond_success()
            return

        if not body.get('data'):
            logger.error('缺少 data 字段')
            self._respond_success()
            return

        # ============================================================
        # 2. 使用平台公钥解密
        # ============================================================
        try:
            decrypted = decrypt_with_public_key(body['data'], CONFIG['platformPublicKey'])
        except Exception as e:
            logger.error('解密失败: %s', str(e))
            self._respond_success()
            return

        try:
            notice = json.loads(decrypted)
        except (ValueError, TypeError):
            logger.error('JSON 解析失败: %s', decrypted)
            self._respond_success()
            return

        # ============================================================
        # 3. 处理业务逻辑
        # ============================================================
        order_id = notice.get('orderId', '')
        merchant_order_no = notice.get('merchantOrderNo', '')
        order_type = notice.get('orderType', '')      # PayIn 或 PayOut
        status = notice.get('status', -1)              # 2=成功, 3=失败
        amount = notice.get('amount', '0')
        fee = notice.get('fee', '0')
        pay_type = notice.get('payType', '')

        logger.info(
            'orderId=%s merchantOrderNo=%s type=%s status=%d amount=%s fee=%s',
            order_id, merchant_order_no, order_type, status, amount, fee
        )

        # 注意: 必须做幂等性判断，同一订单可能收到多次回调
        # 建议根据 merchantOrderNo 查询本地订单状态，已处理则直接返回 success

        if status == 2:
            # ===== 支付成功 =====
            # TODO: 更新本地订单状态为成功
            # TODO: 代收 -- 给用户加款 / 代付 -- 确认打款完成
            logger.info('订单 %s 支付成功', merchant_order_no)

        elif status == 3:
            # ===== 支付失败 =====
            # TODO: 更新本地订单状态为失败
            # TODO: 代付失败 -- 解冻用户余额
            logger.info('订单 %s 支付失败', merchant_order_no)

        else:
            logger.info('订单 %s 未知状态: %s', merchant_order_no, status)

        # ============================================================
        # 4. 必须返回 "success"，否则平台会重试
        # ============================================================
        self._respond_success()

    def _respond_success(self):
        """返回 HTTP 200 + 'success'"""
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.end_headers()
        self.wfile.write(b'success')

    def log_message(self, format, *args):
        """覆盖默认日志，使用 logging 模块"""
        logger.info(format, *args)


def main():
    port = CONFIG.get('callbackPort', 8080)
    server = HTTPServer(('0.0.0.0', port), CallbackHandler)
    logger.info('回调服务启动，监听端口 %d ...', port)
    logger.info('按 Ctrl+C 停止')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info('回调服务已停止')
        server.server_close()


if __name__ == '__main__':
    main()
