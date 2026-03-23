"""
RaftPay RSA 加解密工具

算法: RSA/ECB/PKCS1Padding
私钥格式: PKCS8 (Base64)
公钥格式: X509/SPKI (Base64)
分段加密块: keySize - 11 字节 (2048位密钥 = 245字节)
分段解密块: keySize 字节 (2048位密钥 = 256字节)

Python 3.6+ 兼容，需要 pycryptodome 依赖
"""

import base64
import re

from Crypto.PublicKey import RSA
from Crypto.Util.number import bytes_to_long, long_to_bytes


def _clean_key(key_str):
    """清理密钥字符串，移除 PEM 头尾和空白"""
    key_str = re.sub(r'-----BEGIN.*?-----', '', key_str)
    key_str = re.sub(r'-----END.*?-----', '', key_str)
    key_str = re.sub(r'\s', '', key_str)
    return key_str


def _to_pem_private(base64_key):
    """将 Base64 密钥转为 PEM 格式私钥"""
    cleaned = _clean_key(base64_key)
    lines = [cleaned[i:i + 64] for i in range(0, len(cleaned), 64)]
    return '-----BEGIN PRIVATE KEY-----\n' + '\n'.join(lines) + '\n-----END PRIVATE KEY-----'


def _to_pem_public(base64_key):
    """将 Base64 密钥转为 PEM 格式公钥"""
    cleaned = _clean_key(base64_key)
    lines = [cleaned[i:i + 64] for i in range(0, len(cleaned), 64)]
    return '-----BEGIN PUBLIC KEY-----\n' + '\n'.join(lines) + '\n-----END PUBLIC KEY-----'


def _pkcs1_v15_type1_pad(data, key_size):
    """PKCS#1 v1.5 Type 1 填充（用于私钥加密）"""
    padding_len = key_size - len(data) - 3
    if padding_len < 8:
        raise ValueError('数据块过长，无法进行 PKCS1 填充')
    return b'\x00\x01' + b'\xff' * padding_len + b'\x00' + data


def _pkcs1_v15_type1_unpad(padded):
    """移除 PKCS#1 v1.5 Type 1 填充"""
    if len(padded) < 11:
        raise ValueError('填充数据过短')
    if padded[0:2] != b'\x00\x01':
        raise ValueError('无效的 PKCS1 Type 1 填充头')
    idx = padded.index(b'\x00', 2)
    return padded[idx + 1:]


def encrypt_with_private_key(plain_text, private_key_base64):
    """
    使用商户私钥加密数据（商户 -> 平台）

    :param plain_text:          明文 JSON 字符串
    :param private_key_base64:  商户私钥（Base64 编码）
    :return: Base64 编码的加密数据
    """
    pem = _to_pem_private(private_key_base64)
    key = RSA.import_key(pem)
    key_size = key.size_in_bytes()  # 2048位 = 256字节
    max_block = key_size - 11       # PKCS1Padding 占 11 字节

    data = plain_text.encode('utf-8')
    encrypted = b''
    offset = 0

    while offset < len(data):
        block_len = min(max_block, len(data) - offset)
        block = data[offset:offset + block_len]

        # PKCS1 Type 1 填充 + 私钥运算
        padded = _pkcs1_v15_type1_pad(block, key_size)
        m = bytes_to_long(padded)
        c = long_to_bytes(key._decrypt(m), key_size)

        encrypted += c
        offset += block_len

    return base64.b64encode(encrypted).decode('ascii')


def decrypt_with_public_key(encrypted_base64, public_key_base64):
    """
    使用平台公钥解密数据（平台 -> 商户，用于回调解密）

    :param encrypted_base64:   Base64 编码的加密数据
    :param public_key_base64:  平台公钥（Base64 编码）
    :return: 解密后的 JSON 字符串
    """
    pem = _to_pem_public(public_key_base64)
    key = RSA.import_key(pem)
    key_size = key.size_in_bytes()  # 2048位 = 256字节

    data = base64.b64decode(encrypted_base64)
    if len(data) == 0:
        raise ValueError('Base64 解码后数据为空')

    decrypted = b''
    offset = 0

    while offset < len(data):
        block_len = min(key_size, len(data) - offset)
        block = data[offset:offset + block_len]

        # 公钥运算
        m = bytes_to_long(block)
        decrypted_long = pow(m, key.e, key.n)
        decrypted_padded = long_to_bytes(decrypted_long, key_size)

        # 移除 PKCS1 Type 1 填充
        plain_block = _pkcs1_v15_type1_unpad(decrypted_padded)
        decrypted += plain_block
        offset += block_len

    return decrypted.decode('utf-8')
