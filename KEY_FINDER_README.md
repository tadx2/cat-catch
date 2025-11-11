# HLS Real Key Finder - Python实现

## 概述

这是基于 cat-catch 浏览器扩展中 "寻找真实密钥"（Searching for Real Key）功能的 Python 实现。可以用于在本地查找 HLS 加密视频流的真实 AES-128 密钥。

## 功能特性

✅ **AES-128 解密** - 支持 AES-128-CBC 模式解密
✅ **媒体格式检测** - 通过文件头魔数验证解密是否成功
✅ **批量密钥测试** - 自动遍历候选密钥列表
✅ **多格式支持** - 支持 fMP4, MPEG-TS, WebM, MP3, AAC 等格式
✅ **灵活的密钥格式** - 支持 Base64 和 Hex 格式的密钥输入

## 支持的媒体格式

| 格式 | 文件头魔数 | 说明 |
|------|-----------|------|
| fMP4 | `ftyp` / `styp` | ISO BMFF 容器 |
| moof | `moof` | fMP4 媒体片段 |
| WebM | `0x1A 0x45 0xDF 0xA3` | WebM/Matroska |
| MP3 | `ID3` / `0xFF 0xEx` | MP3 音频 |
| AAC | `0xFF 0xFx` | AAC ADTS |
| MPEG-TS | `0x47` (每188字节) | MPEG传输流 |

## 安装依赖

```bash
pip install -r requirements_key_finder.txt
```

依赖项：
- `pycryptodome` - AES 加密/解密
- `requests` - HTTP 请求下载切片

## 使用方法

### 方法1: 命令行使用

```bash
python search_real_key.py <TS_URL> <key1> [key2] [key3] ...
```

**示例：**

```bash
python search_real_key.py \
  "https://example.com/segment0.ts" \
  "AAAAAAAAAAAAAAAAAAAAAA==" \
  "YWJjZGVmZ2hpamtsbW5vcA==" \
  "0123456789abcdef0123456789abcdef"
```

### 方法2: 在Python代码中使用

```python
from search_real_key import HLSKeyFinder

# 配置
ts_url = "https://example.com/segment0.ts"
candidate_keys = [
    "AAAAAAAAAAAAAAAAAAAAAA==",  # Base64格式
    "0123456789abcdef0123456789abcdef"  # Hex格式
]

# 创建查找器
finder = HLSKeyFinder(ts_url, candidate_keys, sn=0)

# 搜索真实密钥
result = finder.search()

if result:
    key, decrypted_data = result
    print(f"找到真实密钥: {key}")

    # 保存解密后的数据
    with open("output.ts", "wb") as f:
        f.write(decrypted_data)
```

### 方法3: 使用自定义IV

```python
from search_real_key import HLSKeyFinder

# 自定义IV（16字节）
custom_iv = bytes.fromhex("00112233445566778899aabbccddeeff")

finder = HLSKeyFinder(
    ts_url="https://example.com/segment0.ts",
    keys=["YWJjZGVmZ2hpamtsbW5vcA=="],
    iv=custom_iv,
    sn=0
)

result = finder.search()
```

## 如何获取候选密钥？

与浏览器扩展不同，Python版本无法自动从网页中捕获密钥。以下是几种获取候选密钥的方法：

### 方法1: 从M3U8播放列表中提取

许多HLS流的密钥URL会在M3U8文件中指定：

```python
import requests
import re
import base64

# 下载M3U8
m3u8_content = requests.get("https://example.com/playlist.m3u8").text

# 提取密钥URL
for line in m3u8_content.split('\n'):
    if line.startswith('#EXT-X-KEY:'):
        # 提取URI
        uri_match = re.search(r'URI="([^"]+)"', line)
        if uri_match:
            key_url = uri_match.group(1)

            # 下载密钥
            key_bytes = requests.get(key_url).content
            if len(key_bytes) == 16:
                key_base64 = base64.b64encode(key_bytes).decode()
                print(f"密钥: {key_base64}")
```

### 方法2: 使用浏览器开发者工具

1. **打开开发者工具**（F12）
2. **切换到 Network 标签**
3. **播放视频**，观察网络请求
4. **查找可疑的密钥请求**：
   - 大小恰好为 16 字节
   - URL 包含 "key" 字样
   - Content-Type: `application/octet-stream`

5. **在控制台中转换密钥**：

```javascript
// 下载密钥并转换为Base64
const response = await fetch('密钥URL').then(r => r.arrayBuffer());
const base64 = btoa(String.fromCharCode(...new Uint8Array(response)));
console.log('Base64密钥:', base64);

// 或转换为Hex
const hex = Array.from(new Uint8Array(response))
    .map(b => b.toString(16).padStart(2, '0'))
    .join('');
console.log('Hex密钥:', hex);
```

### 方法3: 使用cat-catch扩展收集密钥

1. 安装 cat-catch 浏览器扩展
2. 启用"捕获密钥"功能
3. 播放视频
4. 从扩展界面复制收集到的密钥
5. 在Python脚本中使用这些密钥

### 方法4: 使用mitmproxy等抓包工具

```bash
# 启动mitmproxy
mitmproxy -p 8080

# 设置浏览器代理为 127.0.0.1:8080
# 播放视频，在mitmproxy中查找16字节的响应
```

## 工作原理

### 核心算法流程

```
┌─────────────────────────────────────────────────────────────┐
│ 1. 下载第一个TS切片                                          │
│    GET https://example.com/segment0.ts                      │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. 检查是否需要解密                                          │
│    通过文件头魔数判断是否为有效媒体格式                        │
│    - 如果已经是有效格式 → 不需要密钥                          │
│    - 否则 → 需要解密                                         │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. 遍历候选密钥列表                                          │
│    for key in candidate_keys:                               │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. AES-128-CBC 解密                                          │
│    cipher = AES.new(key, AES.MODE_CBC, iv)                  │
│    decrypted = cipher.decrypt(encrypted_data)               │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. 验证解密结果                                              │
│    检查解密后的数据是否符合媒体格式                            │
│    - fMP4: ftyp/styp box                                    │
│    - MPEG-TS: 同步字节 0x47                                 │
│    - MP3: ID3标签或帧头                                      │
│    - 等等...                                                 │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
                  ┌─────────────────┐
                  │ 格式有效？       │
                  └─────────────────┘
                    │             │
                   是            否
                    │             │
                    ▼             ▼
            ┌──────────┐    ┌──────────┐
            │找到真实密钥│    │尝试下一个 │
            │   返回   │    │   密钥   │
            └──────────┘    └──────────┘
```

### AES-128-CBC 解密详解

```python
# IV (初始化向量)
# - 如果M3U8中指定了IV，使用指定的IV
# - 否则使用默认IV: [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,序号]

# 解密过程
cipher = AES.new(key, AES.MODE_CBC, iv)
decrypted_data = cipher.decrypt(encrypted_data)

# 注意：
# - 数据长度必须是16的倍数（AES块大小）
# - CBC模式下，IV对解密结果至关重要
# - 每个切片可能使用不同的IV（通常是切片序号）
```

## 与浏览器扩展的对比

| 特性 | 浏览器扩展 | Python实现 |
|------|-----------|-----------|
| **密钥收集** | ✅ 自动Hook API捕获 | ❌ 需要手动提供 |
| **解密算法** | ✅ AES-128 | ✅ AES-128 |
| **格式检测** | ✅ 7种格式 | ✅ 7种格式 |
| **批量测试** | ✅ 自动遍历 | ✅ 自动遍历 |
| **使用场景** | 🌐 浏览器内使用 | 💻 命令行/脚本 |
| **自动化** | ⚠️ 需要手动操作 | ✅ 可完全自动化 |
| **跨平台** | ⚠️ 需要浏览器 | ✅ 任何支持Python的平台 |

**优势：**
- ✅ 可以集成到自动化脚本中
- ✅ 支持批量处理
- ✅ 可以自定义更多验证逻辑
- ✅ 不依赖浏览器环境

**劣势：**
- ❌ 无法自动捕获网页中的密钥
- ❌ 需要手动从浏览器/抓包工具获取密钥

## 完整工作流程示例

### 场景：下载加密的HLS视频

```python
#!/usr/bin/env python3
import requests
import re
import base64
from search_real_key import HLSKeyFinder

# 步骤1：解析M3U8播放列表
m3u8_url = "https://example.com/playlist.m3u8"
m3u8_content = requests.get(m3u8_url).text

# 步骤2：提取加密信息
key_uri = None
iv = None
segments = []

for line in m3u8_content.split('\n'):
    line = line.strip()

    # 提取密钥URI
    if line.startswith('#EXT-X-KEY:'):
        uri_match = re.search(r'URI="([^"]+)"', line)
        if uri_match:
            key_uri = uri_match.group(1)

        iv_match = re.search(r'IV=0x([0-9a-fA-F]+)', line)
        if iv_match:
            iv = bytes.fromhex(iv_match.group(1))

    # 收集所有切片
    elif line and not line.startswith('#'):
        segments.append(line)

# 步骤3：下载官方密钥（作为候选密钥之一）
candidate_keys = []
if key_uri:
    if not key_uri.startswith('http'):
        base_url = m3u8_url.rsplit('/', 1)[0]
        key_uri = f"{base_url}/{key_uri}"

    key_bytes = requests.get(key_uri).content
    if len(key_bytes) == 16:
        candidate_keys.append(base64.b64encode(key_bytes).decode())

# 步骤4：添加其他候选密钥（从浏览器等途径获取）
candidate_keys.extend([
    "YWJjZGVmZ2hpamtsbW5vcA==",  # 从浏览器捕获的密钥1
    "MTIzNDU2Nzg5MGFiY2RlZg==",  # 从浏览器捕获的密钥2
])

# 步骤5：查找真实密钥
if segments:
    first_segment = segments[0]
    if not first_segment.startswith('http'):
        base_url = m3u8_url.rsplit('/', 1)[0]
        first_segment = f"{base_url}/{first_segment}"

    finder = HLSKeyFinder(first_segment, candidate_keys, iv=iv)
    result = finder.search()

    if result:
        real_key, _ = result
        print(f"找到真实密钥: {real_key}")

        # 步骤6：使用真实密钥下载并解密所有切片
        # （这里可以继续实现完整的下载和合并逻辑）
```

## 高级用法

### 自定义格式检测

如果需要支持其他格式，可以扩展 `MediaFormatChecker` 类：

```python
from search_real_key import MediaFormatChecker, HLSKeyFinder

class CustomFormatChecker(MediaFormatChecker):
    @staticmethod
    def check(data: bytes) -> bool:
        # 先检查标准格式
        if MediaFormatChecker.check(data):
            return True

        # 添加自定义格式检测
        # 例如：检测 FLV 格式
        if len(data) >= 4 and data[0:3] == b'FLV':
            print("  ✓ 检测到 FLV 格式")
            return True

        return False

# 使用自定义检测器
finder = HLSKeyFinder(ts_url, keys)
finder.checker = CustomFormatChecker()
result = finder.search()
```

### 并行测试密钥（提高速度）

```python
from concurrent.futures import ThreadPoolExecutor
from search_real_key import HLSKeyFinder
import base64

def test_key(args):
    """测试单个密钥"""
    encrypted_data, key_str, iv, checker = args

    try:
        key_bytes = base64.b64decode(key_str)
        if len(key_bytes) != 16:
            return None

        from Crypto.Cipher import AES
        cipher = AES.new(key_bytes, AES.MODE_CBC, iv)
        decrypted = cipher.decrypt(encrypted_data)

        if checker.check(decrypted):
            return (key_str, decrypted)
    except:
        pass

    return None

# 并行测试
finder = HLSKeyFinder(ts_url, candidate_keys)
encrypted_data = finder.download_segment()

with ThreadPoolExecutor(max_workers=10) as executor:
    args_list = [
        (encrypted_data, key, finder.iv, finder.checker)
        for key in candidate_keys
    ]

    results = executor.map(test_key, args_list)

    for result in results:
        if result:
            key, decrypted = result
            print(f"找到真实密钥: {key}")
            break
```

## 故障排除

### 问题1：所有密钥都验证失败

**可能原因：**
- IV不正确
- 密钥格式错误
- 加密方式不是AES-128-CBC
- 数据本身已损坏

**解决方案：**
```python
# 1. 检查IV
# 尝试不同的IV
for sn in range(10):
    finder = HLSKeyFinder(ts_url, keys, sn=sn)
    result = finder.search()
    if result:
        break

# 2. 检查密钥格式
import base64
key_str = "your_key_string"

# Base64解码
try:
    key_bytes = base64.b64decode(key_str)
    print(f"密钥长度: {len(key_bytes)} 字节")
    print(f"Hex: {key_bytes.hex()}")
except:
    print("Base64解码失败")
```

### 问题2：解密后的数据格式无法识别

**可能原因：**
- 数据使用了不常见的容器格式
- PKCS7填充未正确处理

**解决方案：**
```python
# 手动检查解密后的数据
decrypted_data = ...  # 解密后的数据

# 保存并使用ffprobe检查
with open("test.bin", "wb") as f:
    f.write(decrypted_data)

# 在命令行运行:
# ffprobe test.bin
```

### 问题3：下载切片失败

**可能原因：**
- 需要特定的HTTP头
- 需要认证
- URL已过期

**解决方案：**
```python
# 修改download_segment方法，添加自定义头
import requests

headers = {
    'User-Agent': 'Mozilla/5.0 ...',
    'Referer': 'https://example.com',
    'Origin': 'https://example.com',
}

response = requests.get(ts_url, headers=headers)
```

## 安全和法律声明

⚠️ **重要提示：**

1. **版权保护**：此工具用于教育和研究目的。请确保你有权访问和下载相关内容。

2. **合法使用**：仅用于你拥有或有权访问的内容。未经授权破解DRM保护可能违反相关法律。

3. **技术限制**：
   - 此工具仅支持 AES-128 加密
   - 不支持高级 DRM（如 Widevine、FairPlay）
   - 不支持 SAMPLE-AES 或其他加密方式

## 参考资料

- [HLS RFC 8216](https://tools.ietf.org/html/rfc8216) - HTTP Live Streaming 规范
- [AES-128 加密](https://en.wikipedia.org/wiki/Advanced_Encryption_Standard)
- [cat-catch 项目](https://github.com/xifangczy/cat-catch)

## 许可证

本实现遵循 cat-catch 项目的原始许可证。
