#!/usr/bin/env python3
"""
快速密钥查找工具
配合 cat-catch 扩展使用，一键自动化验证真实密钥

使用场景：
1. 在浏览器中用cat-catch打开M3U8解析页面
2. cat-catch会自动捕获疑似密钥
3. 将M3U8 URL和疑似密钥列表复制到这里
4. 自动找出真实密钥

极简用法：
  python quick_find_key.py
  然后按提示输入M3U8 URL和密钥列表即可
"""

import sys
import base64
from auto_find_key import AutoKeyFinder


def interactive_mode():
    """交互式模式"""
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║         快速密钥查找工具（配合cat-catch使用）                ║")
    print("╚══════════════════════════════════════════════════════════════╝\n")

    print("📝 使用说明：")
    print("   1. 在浏览器中用cat-catch打开M3U8")
    print("   2. 查看「寻找到疑似密钥」下拉框")
    print("   3. 复制M3U8 URL和所有密钥到这里\n")
    print("="*60 + "\n")

    # 输入M3U8 URL
    print("请输入 M3U8 播放列表地址：")
    m3u8_url = input("📋 M3U8 URL: ").strip()

    if not m3u8_url:
        print("❌ 错误：URL不能为空")
        return

    print(f"\n✓ URL已接收: {m3u8_url[:80]}...\n")

    # 输入密钥列表
    print("请输入疑似密钥列表（每行一个，输入完成后输入空行）：")
    print("💡 提示：可以从cat-catch的下拉框中复制多个密钥")
    print("-"*60)

    keys = []
    line_num = 1
    while True:
        try:
            line = input(f"密钥 {line_num}: ").strip()
            if not line:
                break
            if line and len(line) > 10:  # 简单验证
                keys.append(line)
                line_num += 1
        except EOFError:
            break
        except KeyboardInterrupt:
            print("\n\n❌ 用户取消")
            return

    if not keys:
        print("\n⚠️  未输入密钥，将只使用M3U8中的官方密钥")

    print(f"\n✓ 接收到 {len(keys)} 个候选密钥\n")
    print("="*60)
    print("开始自动查找真实密钥...")
    print("="*60 + "\n")

    # 运行查找
    finder = AutoKeyFinder(m3u8_url, extra_keys=keys)
    result = finder.run()

    if result:
        real_key, info = result
        print("\n" + "╔" + "="*58 + "╗")
        print("║" + " "*18 + "🎉 成功找到真实密钥！" + " "*18 + "║")
        print("╚" + "="*58 + "╝\n")

        print(f"密钥 (Base64): {real_key}\n")

        # 转换为Hex
        try:
            key_bytes = base64.b64decode(real_key)
            print(f"密钥 (Hex):    {key_bytes.hex()}\n")
        except:
            pass

        print("="*60)
        print("💾 保存密钥到文件")
        print("="*60)

        # 保存到文件
        with open('found_key.txt', 'w', encoding='utf-8') as f:
            f.write(f"M3U8 URL: {m3u8_url}\n")
            f.write(f"真实密钥 (Base64): {real_key}\n")
            try:
                key_bytes = base64.b64decode(real_key)
                f.write(f"真实密钥 (Hex): {key_bytes.hex()}\n")
            except:
                pass
            f.write(f"加密方法: {info['method']}\n")
            if info['iv']:
                f.write(f"IV: {info['iv']}\n")

        print("✓ 密钥已保存到: found_key.txt\n")

        print("="*60)
        print("📥 使用密钥下载视频")
        print("="*60)
        print("你可以使用以下工具下载：\n")

        key_hex = base64.b64decode(real_key).hex() if len(real_key) <= 100 else real_key

        print(f"1. N_m3u8DL-CLI:")
        print(f"   N_m3u8DL-CLI \"{m3u8_url}\" --enableDelAfterDone --key {key_hex}\n")

        print(f"2. ffmpeg:")
        print(f"   ffmpeg -decryption_key {key_hex} -i \"{m3u8_url}\" -c copy output.mp4\n")

        return 0
    else:
        print("\n" + "╔" + "="*58 + "╗")
        print("║" + " "*20 + "❌ 未找到真实密钥" + " "*20 + "║")
        print("╚" + "="*58 + "╝\n")

        print("可能的原因：")
        print("  1. cat-catch捕获的密钥中没有真实密钥")
        print("  2. 需要等待视频播放一段时间，让cat-catch捕获更多密钥")
        print("  3. 视频使用了不支持的加密方式\n")

        print("💡 建议：")
        print("  1. 在浏览器中播放视频一段时间")
        print("  2. 刷新cat-catch的M3U8解析页面")
        print("  3. 检查是否有更多疑似密钥出现")
        print("  4. 重新运行此工具并提供新的密钥列表\n")

        return 1


def quick_mode(m3u8_url: str, keys_text: str):
    """
    快速模式：从命令行或文件读取

    Args:
        m3u8_url: M3U8地址
        keys_text: 密钥列表文本（每行一个密钥）
    """
    keys = [k.strip() for k in keys_text.strip().split('\n') if k.strip()]

    print(f"M3U8 URL: {m3u8_url}")
    print(f"候选密钥数量: {len(keys)}\n")

    finder = AutoKeyFinder(m3u8_url, extra_keys=keys)
    result = finder.run()

    if result:
        real_key, _ = result
        print(f"\n✅ 真实密钥: {real_key}\n")
        return 0
    else:
        print(f"\n❌ 未找到真实密钥\n")
        return 1


def paste_mode():
    """
    粘贴模式：从cat-catch直接复制所有内容

    用户可以直接从cat-catch的界面复制M3U8信息和密钥列表
    """
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║         粘贴模式 - 从cat-catch直接复制                       ║")
    print("╚══════════════════════════════════════════════════════════════╝\n")

    print("📋 请粘贴从cat-catch复制的内容（包含M3U8 URL和密钥）")
    print("   粘贴完成后，输入空行并按两次回车：\n")
    print("-"*60)

    lines = []
    empty_count = 0

    while True:
        try:
            line = input()
            if not line.strip():
                empty_count += 1
                if empty_count >= 2:
                    break
            else:
                empty_count = 0
                lines.append(line.strip())
        except EOFError:
            break
        except KeyboardInterrupt:
            print("\n\n❌ 用户取消")
            return

    if not lines:
        print("\n❌ 错误：未输入任何内容")
        return

    print(f"\n✓ 接收到 {len(lines)} 行内容\n")

    # 智能解析内容
    m3u8_url = None
    keys = []

    for line in lines:
        # 查找M3U8 URL
        if '.m3u8' in line.lower():
            if line.startswith('http'):
                m3u8_url = line
            else:
                # 从文本中提取URL
                import re
                url_match = re.search(r'https?://[^\s<>"]+\.m3u8[^\s<>"]*', line)
                if url_match:
                    m3u8_url = url_match.group(0)

        # 查找Base64格式的密钥（通常以==结尾或者长度24的倍数）
        if len(line) >= 20 and '/' not in line and '\\' not in line:
            # 简单的Base64验证
            try:
                test_decode = base64.b64decode(line)
                if len(test_decode) == 16:
                    keys.append(line)
            except:
                pass

    if not m3u8_url:
        print("❌ 错误：未找到M3U8 URL")
        print("   请确保复制的内容包含完整的M3U8地址\n")
        return

    print(f"🎯 解析结果：")
    print(f"   M3U8 URL: {m3u8_url}")
    print(f"   候选密钥: {len(keys)} 个\n")

    if not keys:
        print("⚠️  警告：未识别到候选密钥")
        print("   将只使用M3U8中的官方密钥\n")

    # 运行查找
    finder = AutoKeyFinder(m3u8_url, extra_keys=keys)
    result = finder.run()

    if result:
        real_key, info = result
        print("\n🎉 成功找到真实密钥！")
        print(f"密钥: {real_key}\n")
        return 0
    else:
        print("\n❌ 未找到真实密钥\n")
        return 1


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='快速密钥查找工具 - 配合cat-catch使用',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用模式:

1. 交互模式（推荐）:
   python quick_find_key.py

   然后按提示输入M3U8 URL和密钥列表

2. 粘贴模式:
   python quick_find_key.py --paste

   直接从cat-catch复制所有内容并粘贴

3. 快速模式:
   python quick_find_key.py -u "https://example.com/playlist.m3u8" -k keys.txt

   从文件读取密钥列表（每行一个密钥）

4. 命令行模式:
   python quick_find_key.py -u "https://example.com/playlist.m3u8" \\
     --keys-inline "key1" "key2" "key3"

示例工作流程:
   1. 浏览器中用cat-catch打开视频的M3U8
   2. 等待cat-catch捕获疑似密钥
   3. 复制M3U8 URL
   4. 复制所有疑似密钥
   5. 运行本工具: python quick_find_key.py
   6. 粘贴URL和密钥
   7. 获得真实密钥！
        """
    )

    parser.add_argument('-u', '--url', help='M3U8播放列表URL')
    parser.add_argument('-k', '--keys-file', help='密钥列表文件（每行一个）')
    parser.add_argument('--keys-inline', nargs='*', help='直接指定密钥列表')
    parser.add_argument('--paste', action='store_true', help='粘贴模式')

    args = parser.parse_args()

    # 粘贴模式
    if args.paste:
        return paste_mode()

    # 快速模式
    if args.url and (args.keys_file or args.keys_inline):
        if args.keys_file:
            try:
                with open(args.keys_file, 'r', encoding='utf-8') as f:
                    keys_text = f.read()
            except Exception as e:
                print(f"❌ 错误：无法读取密钥文件: {e}")
                return 1
        else:
            keys_text = '\n'.join(args.keys_inline)

        return quick_mode(args.url, keys_text)

    # 交互模式（默认）
    return interactive_mode()


if __name__ == "__main__":
    sys.exit(main())
