#!/usr/bin/env python3
"""
HLS Real Key Finder - Python实现
用于查找HLS加密视频流的真实密钥

功能：
1. 下载第一个TS切片
2. 使用候选密钥列表进行AES-128解密尝试
3. 通过文件格式魔数验证解密是否成功
4. 返回真实可用的密钥

基于cat-catch项目的searchingForRealKey功能
"""

import base64
import requests
from Crypto.Cipher import AES
from typing import List, Optional, Tuple
import binascii


class MediaFormatChecker:
    """媒体格式检测器 - 通过文件头魔数识别"""

    @staticmethod
    def check(data: bytes) -> bool:
        """
        检查数据是否为有效的媒体格式

        支持的格式：
        - fMP4 (ISO BMFF)
        - moof box
        - WebM
        - MP3 (ID3 / MPEG frame)
        - AAC (ADTS)
        - MPEG-TS
        """
        if len(data) < 8:
            return False

        # fMP4格式: ftyp 或 styp box (字节4-7)
        # 例如: "ftypisom" 或 "styp"
        if (data[4] == 0x73 or data[4] == 0x66) and \
           data[5] == 0x74 and data[6] == 0x79 and data[7] == 0x70:
            print("  ✓ 检测到 fMP4 格式 (ftyp/styp box)")
            return True

        # moof box
        if data[4] == 0x6d and data[5] == 0x6f and \
           data[6] == 0x6f and data[7] == 0x66:
            print("  ✓ 检测到 fMP4 格式 (moof box)")
            return True

        # WebM格式: EBML header
        if data[0] == 0x1a and data[1] == 0x45 and \
           data[2] == 0xdf and data[3] == 0xa3:
            print("  ✓ 检测到 WebM 格式")
            return True

        # MP3 ID3标签
        if data[0] == 0x49 and data[1] == 0x44 and data[2] == 0x33:
            print("  ✓ 检测到 MP3 格式 (ID3)")
            return True

        # MP3 MPEG audio frame header
        if data[0] == 0xff and (data[1] & 0xe0) == 0xe0:
            print("  ✓ 检测到 MP3 格式 (MPEG frame)")
            return True

        # AAC ADTS header
        if data[0] == 0xff and (data[1] & 0xf0) == 0xf0:
            print("  ✓ 检测到 AAC 格式 (ADTS)")
            return True

        # MPEG-TS格式: 同步字节0x47每隔188字节出现
        max_check_length = min(512, len(data))
        for i in range(max_check_length):
            if data[i] == 0x47 and (i + 188) < len(data) and \
               data[i + 188] == 0x47:
                print("  ✓ 检测到 MPEG-TS 格式")
                return True

        return False


class HLSKeyFinder:
    """HLS密钥查找器"""

    def __init__(self, ts_url: str, keys: List[str], iv: Optional[bytes] = None,
                 sn: int = 0):
        """
        初始化密钥查找器

        Args:
            ts_url: 第一个TS切片的URL
            keys: 候选密钥列表（Base64编码）
            iv: 初始化向量（IV），如果为None则使用默认IV
            sn: 切片序号，用于生成默认IV
        """
        self.ts_url = ts_url
        self.keys = keys
        self.sn = sn

        # 设置IV
        if iv:
            self.iv = iv
        else:
            # 默认IV: 前15字节为0，最后1字节为序号
            self.iv = bytes([0] * 15 + [sn])

        self.checker = MediaFormatChecker()

    def download_segment(self) -> bytes:
        """下载TS切片"""
        print(f"正在下载切片: {self.ts_url}")

        try:
            response = requests.get(self.ts_url, timeout=30)
            response.raise_for_status()
            data = response.content
            print(f"  下载完成，大小: {len(data)} 字节")
            return data
        except requests.RequestException as e:
            raise Exception(f"下载切片失败: {e}")

    def decrypt_with_key(self, encrypted_data: bytes, key: bytes) -> bytes:
        """
        使用指定密钥解密数据

        Args:
            encrypted_data: 加密数据
            key: AES密钥（16字节）

        Returns:
            解密后的数据
        """
        # AES-128-CBC解密
        cipher = AES.new(key, AES.MODE_CBC, self.iv)
        decrypted = cipher.decrypt(encrypted_data)
        return decrypted

    def parse_key(self, key_str: str) -> Optional[bytes]:
        """
        解析密钥字符串为字节

        支持格式：
        - Base64编码
        - 十六进制字符串

        Args:
            key_str: 密钥字符串

        Returns:
            密钥字节，如果解析失败返回None
        """
        try:
            # 尝试Base64解码
            key_bytes = base64.b64decode(key_str)
            if len(key_bytes) == 16:
                return key_bytes
        except Exception:
            pass

        try:
            # 尝试十六进制解码
            key_bytes = bytes.fromhex(key_str.replace('0x', '').replace(' ', ''))
            if len(key_bytes) == 16:
                return key_bytes
        except Exception:
            pass

        return None

    def search(self) -> Optional[Tuple[str, bytes]]:
        """
        搜索真实密钥

        Returns:
            (密钥字符串, 解密后的数据) 或 None
        """
        print("\n" + "="*60)
        print("开始搜索真实密钥...")
        print("="*60)

        # 下载切片
        encrypted_data = self.download_segment()

        # 检查是否已经是未加密的
        print("\n检查数据是否需要解密...")
        if self.checker.check(encrypted_data):
            print("\n结果: 数据未加密，不需要密钥！")
            return None

        print("  数据已加密，需要密钥解密")

        # 确保数据长度是16的倍数（AES块大小）
        if len(encrypted_data) % 16 != 0:
            print(f"\n警告: 数据长度({len(encrypted_data)})不是16的倍数，可能不是AES加密数据")

        # 尝试每个候选密钥
        print(f"\n开始尝试 {len(self.keys)} 个候选密钥...")
        print("-"*60)

        for i, key_str in enumerate(self.keys, 1):
            print(f"\n[{i}/{len(self.keys)}] 尝试密钥: {key_str[:32]}...")

            # 解析密钥
            key_bytes = self.parse_key(key_str)
            if not key_bytes:
                print("  ✗ 密钥格式无效，跳过")
                continue

            try:
                # 尝试解密
                decrypted_data = self.decrypt_with_key(encrypted_data, key_bytes)

                # 检查解密后的格式
                if self.checker.check(decrypted_data):
                    print(f"\n{'='*60}")
                    print("成功找到真实密钥！")
                    print(f"{'='*60}")
                    print(f"密钥 (Base64): {base64.b64encode(key_bytes).decode()}")
                    print(f"密钥 (Hex):    {key_bytes.hex()}")
                    print(f"IV (Hex):      {self.iv.hex()}")
                    print(f"{'='*60}\n")
                    return (key_str, decrypted_data)
                else:
                    print("  ✗ 解密后格式验证失败")

            except Exception as e:
                print(f"  ✗ 解密失败: {e}")

        print(f"\n{'='*60}")
        print("未找到真实密钥")
        print(f"{'='*60}\n")
        return None


def main():
    """示例用法"""
    import sys

    print("""
╔══════════════════════════════════════════════════════════════╗
║         HLS Real Key Finder - Python版本                     ║
║         基于cat-catch项目的searchingForRealKey功能           ║
╚══════════════════════════════════════════════════════════════╝
    """)

    # 示例配置
    # 请替换为实际的TS切片URL和候选密钥列表

    if len(sys.argv) < 3:
        print("使用方法:")
        print("  python search_real_key.py <TS_URL> <key1> [key2] [key3] ...")
        print()
        print("参数说明:")
        print("  TS_URL:  第一个TS切片的URL")
        print("  key1-N:  候选密钥列表（Base64或Hex格式）")
        print()
        print("示例:")
        print('  python search_real_key.py \\')
        print('    "https://example.com/segment0.ts" \\')
        print('    "AAAAAAAAAAAAAAAAAAAAAA==" \\')
        print('    "YWJjZGVmZ2hpamtsbW5vcA==" \\')
        print('    "0123456789abcdef0123456789abcdef"')
        print()

        # 演示模式
        print("="*60)
        print("演示模式: 显示如何在代码中使用")
        print("="*60)
        print("""
# 示例代码:
from search_real_key import HLSKeyFinder

# 配置
ts_url = "https://example.com/segment0.ts"
candidate_keys = [
    "AAAAAAAAAAAAAAAAAAAAAA==",  # Base64格式
    "YWJjZGVmZ2hpamtsbW5vcA==",  # Base64格式
    "0123456789abcdef0123456789abcdef"  # Hex格式
]

# 可选: 自定义IV
# iv = bytes.fromhex("00000000000000000000000000000000")
iv = None  # 使用默认IV (前15字节为0，最后1字节为序号0)

# 创建查找器
finder = HLSKeyFinder(ts_url, candidate_keys, iv=iv, sn=0)

# 搜索真实密钥
result = finder.search()

if result:
    key, decrypted_data = result
    print(f"找到真实密钥: {key}")

    # 可以将解密后的数据保存到文件
    with open("decrypted_segment.ts", "wb") as f:
        f.write(decrypted_data)
    print("已保存解密后的切片到 decrypted_segment.ts")
else:
    print("未找到有效密钥或数据未加密")
        """)
        sys.exit(0)

    # 从命令行参数获取配置
    ts_url = sys.argv[1]
    candidate_keys = sys.argv[2:]

    print(f"TS切片URL: {ts_url}")
    print(f"候选密钥数量: {len(candidate_keys)}")
    print()

    # 创建查找器
    finder = HLSKeyFinder(ts_url, candidate_keys, sn=0)

    # 搜索真实密钥
    result = finder.search()

    if result:
        key, decrypted_data = result

        # 保存解密后的数据
        output_file = "decrypted_segment.ts"
        with open(output_file, "wb") as f:
            f.write(decrypted_data)
        print(f"已保存解密后的切片到: {output_file}")
    else:
        if result is None:
            print("提示: 数据可能未加密或所有候选密钥都无效")


if __name__ == "__main__":
    main()
