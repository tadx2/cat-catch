#!/usr/bin/env python3
"""
自动化 HLS Real Key Finder
输入视频地址，自动获取真实密钥

功能：
1. 自动解析M3U8播放列表
2. 提取加密信息（密钥URL、IV、切片列表）
3. 下载官方密钥
4. 验证密钥有效性
5. 如果官方密钥无效，尝试常见变体
6. 支持集成浏览器捕获的密钥
"""

import requests
import re
import base64
import sys
from urllib.parse import urljoin, urlparse
from typing import List, Optional, Dict, Tuple
from search_real_key import HLSKeyFinder, MediaFormatChecker


class M3U8Parser:
    """M3U8播放列表解析器"""

    def __init__(self, url: str):
        self.url = url
        self.base_url = self._get_base_url(url)
        self.content = ""

    def _get_base_url(self, url: str) -> str:
        """获取基础URL"""
        return url.rsplit('/', 1)[0] + '/'

    def download(self) -> str:
        """下载M3U8内容"""
        print(f"📥 下载M3U8播放列表: {self.url}")

        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(self.url, headers=headers, timeout=30)
            response.raise_for_status()
            self.content = response.text
            print(f"   ✓ 下载成功，大小: {len(self.content)} 字节\n")
            return self.content
        except Exception as e:
            raise Exception(f"下载M3U8失败: {e}")

    def parse(self) -> Dict:
        """
        解析M3U8内容

        返回：
        {
            'is_master': bool,           # 是否为主播放列表
            'playlists': [],             # 子播放列表（如果是master）
            'segments': [],              # 媒体切片列表
            'keys': [],                  # 密钥信息列表
            'encryption': {              # 加密信息
                'method': str,
                'uri': str,
                'iv': bytes
            }
        }
        """
        if not self.content:
            self.download()

        print("🔍 解析M3U8内容...")

        result = {
            'is_master': False,
            'playlists': [],
            'segments': [],
            'keys': [],
            'encryption': None
        }

        lines = self.content.split('\n')
        current_encryption = None

        for line in lines:
            line = line.strip()

            # 检测是否为主播放列表
            if line.startswith('#EXT-X-STREAM-INF:'):
                result['is_master'] = True

            # 提取子播放列表
            if result['is_master'] and line and not line.startswith('#'):
                playlist_url = urljoin(self.base_url, line)
                result['playlists'].append(playlist_url)

            # 提取加密信息
            if line.startswith('#EXT-X-KEY:'):
                key_info = self._parse_key_line(line)
                result['keys'].append(key_info)

                # 使用最新的加密信息
                if key_info['method'] != 'NONE':
                    current_encryption = key_info
                    result['encryption'] = key_info

            # 提取媒体切片
            if not result['is_master'] and line and not line.startswith('#'):
                segment_url = urljoin(self.base_url, line)
                result['segments'].append(segment_url)

        # 打印解析结果
        if result['is_master']:
            print(f"   ℹ️  这是主播放列表（Master Playlist）")
            print(f"   📋 找到 {len(result['playlists'])} 个子播放列表\n")
        else:
            print(f"   📋 找到 {len(result['segments'])} 个媒体切片")
            if result['encryption']:
                print(f"   🔐 加密方法: {result['encryption']['method']}")
                if result['encryption']['uri']:
                    print(f"   🔑 密钥URL: {result['encryption']['uri']}")
                if result['encryption']['iv']:
                    print(f"   🎲 IV: {result['encryption']['iv'].hex()}")
            else:
                print(f"   ℹ️  未加密")
            print()

        return result

    def _parse_key_line(self, line: str) -> Dict:
        """解析 #EXT-X-KEY 行"""
        key_info = {
            'method': 'NONE',
            'uri': None,
            'iv': None
        }

        # 提取METHOD
        method_match = re.search(r'METHOD=([^,\s]+)', line)
        if method_match:
            key_info['method'] = method_match.group(1)

        # 提取URI
        uri_match = re.search(r'URI="([^"]+)"', line)
        if uri_match:
            uri = uri_match.group(1)
            key_info['uri'] = urljoin(self.base_url, uri)

        # 提取IV
        iv_match = re.search(r'IV=0x([0-9a-fA-F]+)', line)
        if iv_match:
            key_info['iv'] = bytes.fromhex(iv_match.group(1))

        return key_info


class AutoKeyFinder:
    """自动密钥查找器"""

    def __init__(self, video_url: str, extra_keys: List[str] = None):
        """
        初始化

        Args:
            video_url: M3U8播放列表URL
            extra_keys: 额外的候选密钥（从浏览器等获取）
        """
        self.video_url = video_url
        self.extra_keys = extra_keys or []
        self.m3u8_info = None
        self.official_keys = []

    def run(self) -> Optional[Tuple[str, Dict]]:
        """
        运行自动查找流程

        返回：
            (real_key, info) 或 None
        """
        print("╔══════════════════════════════════════════════════════════════╗")
        print("║         自动化 HLS Real Key Finder                           ║")
        print("╚══════════════════════════════════════════════════════════════╝\n")

        # 步骤1: 解析M3U8
        parser = M3U8Parser(self.video_url)
        self.m3u8_info = parser.parse()

        # 如果是主播放列表，选择第一个子播放列表继续
        if self.m3u8_info['is_master']:
            print("⚠️  检测到主播放列表，将使用第一个子播放列表\n")
            if not self.m3u8_info['playlists']:
                print("❌ 错误：主播放列表中没有子播放列表")
                return None

            # 递归解析第一个子播放列表
            first_playlist = self.m3u8_info['playlists'][0]
            print(f"📌 选择播放列表: {first_playlist}\n")
            parser = M3U8Parser(first_playlist)
            self.m3u8_info = parser.parse()

        # 检查是否有切片
        if not self.m3u8_info['segments']:
            print("❌ 错误：未找到媒体切片")
            return None

        first_segment = self.m3u8_info['segments'][0]
        print(f"🎯 第一个切片: {first_segment}\n")

        # 步骤2: 检查是否加密
        if not self.m3u8_info['encryption']:
            print("ℹ️  视频未加密，不需要密钥\n")
            return None

        encryption = self.m3u8_info['encryption']

        # 检查加密方法
        if encryption['method'] not in ['AES-128', 'AES-128-CBC']:
            print(f"❌ 不支持的加密方法: {encryption['method']}")
            print(f"   本工具仅支持 AES-128 / AES-128-CBC\n")
            return None

        # 步骤3: 下载官方密钥
        if encryption['uri']:
            official_key = self._download_key(encryption['uri'])
            if official_key:
                self.official_keys.append(official_key)

        # 步骤4: 收集所有候选密钥
        candidate_keys = self._collect_candidate_keys()

        if not candidate_keys:
            print("❌ 没有可用的候选密钥")
            print("   提示：你可以使用浏览器开发者工具捕获密钥，然后通过 --keys 参数提供\n")
            return None

        print(f"\n📝 候选密钥总数: {len(candidate_keys)}")
        for i, key in enumerate(candidate_keys[:5], 1):  # 只显示前5个
            print(f"   [{i}] {key[:32]}...")
        if len(candidate_keys) > 5:
            print(f"   ... 还有 {len(candidate_keys) - 5} 个密钥")
        print()

        # 步骤5: 查找真实密钥
        iv = encryption.get('iv')

        print("="*60)
        print("开始测试密钥...")
        print("="*60 + "\n")

        finder = HLSKeyFinder(first_segment, candidate_keys, iv=iv, sn=0)
        result = finder.search()

        if result:
            real_key, decrypted_data = result

            info = {
                'key': real_key,
                'method': encryption['method'],
                'iv': iv.hex() if iv else None,
                'segment_count': len(self.m3u8_info['segments']),
                'first_segment': first_segment,
                'decrypted_size': len(decrypted_data)
            }

            return (real_key, info)
        else:
            return None

    def _download_key(self, key_url: str) -> Optional[str]:
        """下载官方密钥"""
        print(f"🔑 下载官方密钥: {key_url}")

        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(key_url, headers=headers, timeout=30)
            response.raise_for_status()

            key_bytes = response.content

            if len(key_bytes) == 16:
                key_base64 = base64.b64encode(key_bytes).decode()
                print(f"   ✓ 密钥下载成功")
                print(f"   📦 Base64: {key_base64}")
                print(f"   🔢 Hex: {key_bytes.hex()}\n")
                return key_base64
            else:
                print(f"   ⚠️  警告：密钥长度不是16字节 (实际: {len(key_bytes)} 字节)\n")
                return None

        except Exception as e:
            print(f"   ✗ 下载失败: {e}\n")
            return None

    def _collect_candidate_keys(self) -> List[str]:
        """收集所有候选密钥"""
        candidates = []
        seen = set()

        # 1. 官方密钥（最高优先级）
        for key in self.official_keys:
            if key not in seen:
                candidates.append(key)
                seen.add(key)

        # 2. 用户提供的额外密钥
        for key in self.extra_keys:
            if key not in seen:
                candidates.append(key)
                seen.add(key)

        # 3. 如果官方密钥存在，生成一些常见变体
        if self.official_keys:
            variants = self._generate_key_variants(self.official_keys[0])
            for key in variants:
                if key not in seen:
                    candidates.append(key)
                    seen.add(key)

        return candidates

    def _generate_key_variants(self, key_base64: str) -> List[str]:
        """
        生成密钥的常见变体

        有时候官方密钥需要某种转换才是真实密钥
        """
        variants = []

        try:
            key_bytes = base64.b64decode(key_base64)

            # 变体1: 反转字节序
            reversed_bytes = key_bytes[::-1]
            variants.append(base64.b64encode(reversed_bytes).decode())

            # 变体2: 每个字节XOR 0xFF
            xor_bytes = bytes([b ^ 0xFF for b in key_bytes])
            variants.append(base64.b64encode(xor_bytes).decode())

            # 变体3: 前后半部分交换
            mid = len(key_bytes) // 2
            swapped_bytes = key_bytes[mid:] + key_bytes[:mid]
            variants.append(base64.b64encode(swapped_bytes).decode())

        except Exception:
            pass

        return variants


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(
        description='自动化 HLS Real Key Finder - 输入视频地址，自动获取真实密钥',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 基础用法
  python auto_find_key.py "https://example.com/playlist.m3u8"

  # 提供额外的候选密钥（从浏览器捕获）
  python auto_find_key.py "https://example.com/playlist.m3u8" \\
    --keys "YWJjZGVmZ2hpamtsbW5vcA==" "MTIzNDU2Nzg5MGFiY2RlZg=="

  # 保存解密后的第一个切片
  python auto_find_key.py "https://example.com/playlist.m3u8" \\
    --output decrypted.ts
        """
    )

    parser.add_argument('url', help='M3U8播放列表URL')
    parser.add_argument('--keys', '-k', nargs='*', default=[],
                        help='额外的候选密钥（Base64或Hex格式）')
    parser.add_argument('--output', '-o',
                        help='保存解密后的第一个切片到文件')

    args = parser.parse_args()

    # 创建查找器
    finder = AutoKeyFinder(args.url, extra_keys=args.keys)

    # 运行查找
    result = finder.run()

    if result:
        real_key, info = result

        print("\n" + "="*60)
        print("🎉 成功找到真实密钥！")
        print("="*60)
        print(f"密钥 (Base64): {real_key}")

        # 转换为Hex
        try:
            key_bytes = base64.b64decode(real_key)
            print(f"密钥 (Hex):    {key_bytes.hex()}")
        except:
            pass

        print(f"加密方法:      {info['method']}")
        if info['iv']:
            print(f"IV:            {info['iv']}")
        print(f"切片总数:      {info['segment_count']}")
        print("="*60 + "\n")

        # 保存解密后的切片
        if args.output:
            try:
                finder_obj = HLSKeyFinder(
                    info['first_segment'],
                    [real_key],
                    iv=bytes.fromhex(info['iv']) if info['iv'] else None
                )
                encrypted_data = finder_obj.download_segment()
                key_bytes = base64.b64decode(real_key)
                decrypted_data = finder_obj.decrypt_with_key(encrypted_data, key_bytes)

                with open(args.output, 'wb') as f:
                    f.write(decrypted_data)
                print(f"✓ 已保存解密后的切片到: {args.output}\n")
            except Exception as e:
                print(f"✗ 保存失败: {e}\n")

        print("💡 提示：你可以使用这个密钥通过其他工具下载完整视频")
        print("   例如：N_m3u8DL-CLI 或 m3u8-downloader\n")

        return 0
    else:
        print("\n" + "="*60)
        print("❌ 未找到真实密钥")
        print("="*60)
        print("\n可能的原因：")
        print("1. 官方密钥已经是正确的（但验证失败可能是其他问题）")
        print("2. 需要从浏览器中捕获真实密钥")
        print("3. 加密方法不支持（本工具仅支持AES-128）")
        print("4. 视频URL已过期或无法访问\n")

        print("💡 建议：")
        print("1. 使用浏览器开发者工具（F12 -> Network）捕获密钥")
        print("2. 查找大小为16字节的网络请求")
        print("3. 使用 --keys 参数提供这些密钥重新运行\n")

        return 1


if __name__ == "__main__":
    sys.exit(main())
