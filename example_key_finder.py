#!/usr/bin/env python3
"""
HLS Real Key Finder - 使用示例
"""

from search_real_key import HLSKeyFinder
import requests
import re


def example_basic():
    """基础示例：使用已知的候选密钥列表"""
    print("\n" + "="*60)
    print("示例1: 基础用法 - 使用候选密钥列表")
    print("="*60)

    # 配置
    ts_url = "https://example.com/path/to/segment0.ts"
    candidate_keys = [
        "AAAAAAAAAAAAAAAAAAAAAA==",  # 16字节全0的Base64
        "YWJjZGVmZ2hpamtsbW5vcA==",  # "abcdefghijklmnop"的Base64
        "0123456789abcdef0123456789abcdef"  # Hex格式
    ]

    # 创建查找器并搜索
    finder = HLSKeyFinder(ts_url, candidate_keys, sn=0)
    result = finder.search()

    if result:
        key, decrypted_data = result
        print(f"✓ 找到真实密钥: {key}")
        # 保存解密后的数据
        with open("output.ts", "wb") as f:
            f.write(decrypted_data)
    else:
        print("✗ 未找到有效密钥")


def example_with_custom_iv():
    """使用自定义IV"""
    print("\n" + "="*60)
    print("示例2: 使用自定义IV")
    print("="*60)

    ts_url = "https://example.com/segment0.ts"
    candidate_keys = ["YWJjZGVmZ2hpamtsbW5vcA=="]

    # 自定义IV（16字节）
    custom_iv = bytes.fromhex("00112233445566778899aabbccddeeff")

    finder = HLSKeyFinder(ts_url, candidate_keys, iv=custom_iv, sn=0)
    result = finder.search()

    if result:
        print("✓ 成功解密")
    else:
        print("✗ 解密失败")


def example_from_m3u8():
    """从M3U8播放列表中提取信息并查找密钥"""
    print("\n" + "="*60)
    print("示例3: 从M3U8播放列表中提取信息")
    print("="*60)

    m3u8_url = "https://example.com/playlist.m3u8"

    try:
        # 下载M3U8文件
        response = requests.get(m3u8_url)
        m3u8_content = response.text

        # 解析M3U8
        key_uri = None
        first_segment = None
        iv = None

        for line in m3u8_content.split('\n'):
            line = line.strip()

            # 查找密钥URI
            if line.startswith('#EXT-X-KEY:'):
                # 提取URI
                uri_match = re.search(r'URI="([^"]+)"', line)
                if uri_match:
                    key_uri = uri_match.group(1)

                # 提取IV（如果存在）
                iv_match = re.search(r'IV=0x([0-9a-fA-F]+)', line)
                if iv_match:
                    iv = bytes.fromhex(iv_match.group(1))

            # 查找第一个切片
            elif line and not line.startswith('#'):
                first_segment = line
                break

        if not first_segment:
            print("✗ 未找到视频切片")
            return

        # 处理相对URL
        if first_segment.startswith('http'):
            ts_url = first_segment
        else:
            base_url = m3u8_url.rsplit('/', 1)[0]
            ts_url = f"{base_url}/{first_segment}"

        print(f"第一个切片: {ts_url}")

        # 如果M3U8中指定了密钥URL，下载它
        candidate_keys = []
        if key_uri:
            if not key_uri.startswith('http'):
                base_url = m3u8_url.rsplit('/', 1)[0]
                key_uri = f"{base_url}/{key_uri}"

            print(f"密钥URL: {key_uri}")

            # 下载密钥
            key_response = requests.get(key_uri)
            key_bytes = key_response.content

            if len(key_bytes) == 16:
                import base64
                key_base64 = base64.b64encode(key_bytes).decode()
                candidate_keys.append(key_base64)
                print(f"下载到密钥: {key_base64}")

        # 这里可以添加其他候选密钥
        # candidate_keys.extend([...])

        if not candidate_keys:
            print("✗ 没有候选密钥")
            return

        # 创建查找器
        finder = HLSKeyFinder(ts_url, candidate_keys, iv=iv, sn=0)
        result = finder.search()

        if result:
            key, decrypted_data = result
            print(f"✓ 找到真实密钥: {key}")
        else:
            print("✗ 未找到有效密钥")

    except Exception as e:
        print(f"✗ 错误: {e}")


def example_batch_test():
    """批量测试多个可能的密钥"""
    print("\n" + "="*60)
    print("示例4: 批量测试常见密钥")
    print("="*60)

    ts_url = "https://example.com/segment0.ts"

    # 生成一些常见的测试密钥
    import base64
    candidate_keys = []

    # 全0密钥
    candidate_keys.append(base64.b64encode(b'\x00' * 16).decode())

    # 全FF密钥
    candidate_keys.append(base64.b64encode(b'\xff' * 16).decode())

    # 递增序列
    candidate_keys.append(base64.b64encode(bytes(range(16))).decode())

    # 常见字符串
    common_strings = [
        b"0123456789abcdef",
        b"abcdefghijklmnop",
        b"1234567890123456",
        b"passwordpassword",
    ]
    for s in common_strings:
        candidate_keys.append(base64.b64encode(s).decode())

    print(f"测试 {len(candidate_keys)} 个候选密钥...")

    finder = HLSKeyFinder(ts_url, candidate_keys, sn=0)
    result = finder.search()

    if result:
        print("✓ 找到有效密钥")
    else:
        print("✗ 所有测试密钥均无效")


def example_extract_keys_from_browser():
    """
    示例5: 从浏览器抓包工具中提取密钥

    在实际使用中，你可以：
    1. 使用Chrome DevTools的Network面板
    2. 过滤响应大小为16字节的请求
    3. 将这些请求的响应内容作为候选密钥
    """
    print("\n" + "="*60)
    print("示例5: 从浏览器中提取密钥")
    print("="*60)
    print("""
实际操作步骤：

1. 打开浏览器开发者工具 (F12)

2. 切换到 Network (网络) 标签

3. 播放视频，观察网络请求

4. 查找可疑的密钥请求：
   - 大小为 16 字节的请求
   - URL包含 "key" 字样
   - Content-Type 为 application/octet-stream

5. 查看请求的响应内容：
   - 右键点击请求 -> Copy -> Copy response
   - 或者查看 Response 标签页的十六进制视图

6. 将密钥转换为 Base64 或 Hex 格式：

   在浏览器控制台中运行：
   ```javascript
   // 假设响应是 ArrayBuffer
   const response = await fetch('密钥URL').then(r => r.arrayBuffer());
   const base64 = btoa(String.fromCharCode(...new Uint8Array(response)));
   console.log('Base64密钥:', base64);

   // 或者转换为Hex
   const hex = Array.from(new Uint8Array(response))
       .map(b => b.toString(16).padStart(2, '0'))
       .join('');
   console.log('Hex密钥:', hex);
   ```

7. 使用提取到的密钥运行此工具

示例代码：
```python
from search_real_key import HLSKeyFinder

# 从浏览器提取到的密钥
browser_keys = [
    "YWJjZGVmZ2hpamtsbW5vcA==",  # 从请求1提取
    "MTIzNDU2Nzg5MGFiY2RlZg==",  # 从请求2提取
    # ... 更多密钥
]

ts_url = "https://example.com/segment0.ts"
finder = HLSKeyFinder(ts_url, browser_keys)
result = finder.search()
```
    """)


def main():
    """运行所有示例"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║         HLS Real Key Finder - 使用示例                       ║
╚══════════════════════════════════════════════════════════════╝

本文件包含多个使用示例，展示如何使用 search_real_key.py

注意：以下示例使用虚拟URL，实际使用时请替换为真实的URL和密钥。
    """)

    # 取消注释以运行具体示例
    # example_basic()
    # example_with_custom_iv()
    # example_from_m3u8()
    # example_batch_test()
    example_extract_keys_from_browser()


if __name__ == "__main__":
    main()
