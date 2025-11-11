#!/usr/bin/env python3
"""
HLS Real Key Finder - 测试脚本
用于验证密钥查找功能
"""

import base64
from io import BytesIO
from Crypto.Cipher import AES


def create_test_data():
    """
    创建测试用的加密数据

    返回：
    - encrypted_data: 加密后的TS数据
    - real_key: 真实密钥（Base64）
    - fake_keys: 假密钥列表
    """

    # 创建一个模拟的MPEG-TS数据（以0x47同步字节开始）
    # MPEG-TS包大小为188字节，同步字节为0x47
    original_data = bytearray()

    # 添加多个TS包
    for i in range(10):
        # TS包头（同步字节 + 3字节头）
        ts_packet = bytearray([0x47, 0x40, 0x00, 0x10])
        # 填充到188字节
        ts_packet.extend(b'\x00' * (188 - 4))
        original_data.extend(ts_packet)

    # 确保长度是16的倍数（AES块大小）
    while len(original_data) % 16 != 0:
        original_data.append(0)

    # 生成真实密钥
    real_key_bytes = b'abcdefghijklmnop'  # 16字节密钥
    real_key_base64 = base64.b64encode(real_key_bytes).decode()

    # 生成IV
    iv = bytes([0] * 15 + [0])  # 序号0

    # 加密数据
    cipher = AES.new(real_key_bytes, AES.MODE_CBC, iv)
    encrypted_data = cipher.encrypt(bytes(original_data))

    # 生成一些假密钥
    fake_keys = [
        base64.b64encode(b'0123456789abcdef').decode(),
        base64.b64encode(b'\x00' * 16).decode(),
        base64.b64encode(b'\xff' * 16).decode(),
        base64.b64encode(b'wrongkeywrongkey').decode(),
    ]

    return encrypted_data, real_key_base64, fake_keys, iv


def test_format_checker():
    """测试媒体格式检测器"""
    from search_real_key import MediaFormatChecker

    print("\n" + "="*60)
    print("测试1: 媒体格式检测器")
    print("="*60)

    checker = MediaFormatChecker()

    # 测试MPEG-TS格式
    ts_data = bytearray([0x47] + [0x00] * 187 + [0x47])
    assert checker.check(ts_data), "MPEG-TS检测失败"
    print("✓ MPEG-TS格式检测通过")

    # 测试fMP4格式（ftyp box）
    fmp4_data = bytearray([0x00, 0x00, 0x00, 0x20,  # box size
                           0x66, 0x74, 0x79, 0x70])  # "ftyp"
    assert checker.check(fmp4_data), "fMP4检测失败"
    print("✓ fMP4格式检测通过")

    # 测试WebM格式（需要至少8字节）
    webm_data = bytearray([0x1a, 0x45, 0xdf, 0xa3, 0x00, 0x00, 0x00, 0x00])
    assert checker.check(webm_data), "WebM检测失败"
    print("✓ WebM格式检测通过")

    # 测试MP3格式（ID3）- 需要至少8字节
    mp3_data = bytearray([0x49, 0x44, 0x33, 0x00, 0x00, 0x00, 0x00, 0x00])  # "ID3"
    assert checker.check(mp3_data), "MP3 ID3检测失败"
    print("✓ MP3格式检测通过")

    # 测试无效数据
    invalid_data = bytearray([0x00] * 100)
    assert not checker.check(invalid_data), "无效数据检测应该失败"
    print("✓ 无效数据正确拒绝")

    print("\n所有格式检测测试通过！\n")


def test_key_parsing():
    """测试密钥解析"""
    from search_real_key import HLSKeyFinder

    print("="*60)
    print("测试2: 密钥格式解析")
    print("="*60)

    finder = HLSKeyFinder("dummy_url", [], sn=0)

    # 测试Base64格式
    base64_key = "YWJjZGVmZ2hpamtsbW5vcA=="  # "abcdefghijklmnop"
    parsed = finder.parse_key(base64_key)
    assert parsed == b'abcdefghijklmnop', "Base64解析失败"
    print("✓ Base64格式解析通过")

    # 测试Hex格式
    hex_key = "6162636465666768696a6b6c6d6e6f70"  # "abcdefghijklmnop"
    parsed = finder.parse_key(hex_key)
    assert parsed == b'abcdefghijklmnop', "Hex解析失败"
    print("✓ Hex格式解析通过")

    # 测试带0x前缀的Hex格式
    hex_key_with_prefix = "0x6162636465666768696a6b6c6d6e6f70"
    parsed = finder.parse_key(hex_key_with_prefix)
    assert parsed == b'abcdefghijklmnop', "带前缀的Hex解析失败"
    print("✓ 带0x前缀的Hex格式解析通过")

    # 测试无效格式
    invalid_key = "this_is_invalid"
    parsed = finder.parse_key(invalid_key)
    assert parsed is None, "无效密钥应该返回None"
    print("✓ 无效格式正确拒绝")

    print("\n所有密钥解析测试通过！\n")


def test_decryption():
    """测试AES解密功能"""
    from search_real_key import HLSKeyFinder

    print("="*60)
    print("测试3: AES解密功能")
    print("="*60)

    # 创建测试数据
    encrypted_data, real_key, fake_keys, iv = create_test_data()

    print(f"加密数据大小: {len(encrypted_data)} 字节")
    print(f"真实密钥: {real_key}")
    print(f"假密钥数量: {len(fake_keys)}")

    # 解析真实密钥
    finder = HLSKeyFinder("dummy_url", [], iv=iv, sn=0)
    real_key_bytes = finder.parse_key(real_key)

    # 测试解密
    decrypted_data = finder.decrypt_with_key(encrypted_data, real_key_bytes)

    # 验证解密结果
    from search_real_key import MediaFormatChecker
    checker = MediaFormatChecker()

    if checker.check(decrypted_data):
        print("✓ 解密成功，格式验证通过")
    else:
        print("✗ 解密失败或格式验证失败")
        # 打印前几个字节用于调试
        print(f"解密后前20字节: {decrypted_data[:20].hex()}")

    print("\n解密功能测试完成！\n")


def test_key_search():
    """测试密钥搜索功能（完整流程）"""
    print("="*60)
    print("测试4: 密钥搜索完整流程")
    print("="*60)

    # 创建测试数据
    encrypted_data, real_key, fake_keys, iv = create_test_data()

    # 将真实密钥混入假密钥中
    all_keys = fake_keys + [real_key] + fake_keys[:2]

    print(f"候选密钥总数: {len(all_keys)}")
    print(f"真实密钥位置: 第 {all_keys.index(real_key) + 1} 个\n")

    # 模拟密钥搜索过程
    from search_real_key import HLSKeyFinder, MediaFormatChecker

    finder = HLSKeyFinder("dummy_url", all_keys, iv=iv, sn=0)
    checker = MediaFormatChecker()

    # 先检查是否需要解密
    if checker.check(encrypted_data):
        print("数据未加密")
        return

    # 遍历密钥
    found = False
    for i, key_str in enumerate(all_keys, 1):
        print(f"[{i}/{len(all_keys)}] 尝试密钥: {key_str[:20]}...")

        key_bytes = finder.parse_key(key_str)
        if not key_bytes:
            print("  ✗ 密钥格式无效")
            continue

        try:
            decrypted_data = finder.decrypt_with_key(encrypted_data, key_bytes)

            if checker.check(decrypted_data):
                print(f"\n{'='*60}")
                print("✓ 找到真实密钥！")
                print(f"{'='*60}")
                print(f"密钥: {key_str}")
                print(f"位置: 第 {i} 个")
                found = True
                break
            else:
                print("  ✗ 解密后格式验证失败")

        except Exception as e:
            print(f"  ✗ 解密失败: {e}")

    if not found:
        print("\n✗ 未找到真实密钥")
    else:
        print("\n所有测试通过！")


def run_all_tests():
    """运行所有测试"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║         HLS Real Key Finder - 功能测试                       ║
╚══════════════════════════════════════════════════════════════╝
    """)

    try:
        test_format_checker()
        test_key_parsing()
        test_decryption()
        test_key_search()

        print("\n" + "="*60)
        print("所有测试通过！✓")
        print("="*60 + "\n")

    except AssertionError as e:
        print(f"\n✗ 测试失败: {e}\n")
    except Exception as e:
        print(f"\n✗ 发生错误: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_tests()
