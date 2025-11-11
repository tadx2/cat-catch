# 🚀 快速开始 - 自动化获取 HLS Real Key

## 三种使用方式（从简单到高级）

### 方式 1：配合 cat-catch 使用（最简单 ⭐⭐⭐推荐）

**适用场景**：你已经安装了 cat-catch 扩展

```bash
# 1. 安装依赖
pip install pycryptodome requests

# 2. 运行交互式工具
python quick_find_key.py
```

**操作步骤：**

1. 在浏览器中用 cat-catch 打开视频的 M3U8
2. 等待 cat-catch 捕获疑似密钥（通常几秒钟）
3. 复制 M3U8 URL
4. 复制所有疑似密钥
5. 在终端运行 `python quick_find_key.py`
6. 按提示粘贴 URL 和密钥
7. **自动获得真实密钥！**

**示例截图：**
```
请输入 M3U8 播放列表地址：
📋 M3U8 URL: https://example.com/playlist.m3u8

请输入疑似密钥列表（每行一个，输入完成后输入空行）：
密钥 1: AAAAAAAAAAAAAAAAAAAAAA==
密钥 2: YWJjZGVmZ2hpamtsbW5vcA==
密钥 3: MTIzNDU2Nzg5MGFiY2RlZg==
密钥 4: [回车]

✓ 接收到 3 个候选密钥
开始自动查找真实密钥...
...
🎉 成功找到真实密钥！
密钥: YWJjZGVmZ2hpamtsbW5vcA==
```

---

### 方式 2：完全自动化（需要手动提供密钥）

**适用场景**：你已经知道 M3U8 URL，想要自动解析和测试

```bash
# 直接运行
python auto_find_key.py "https://example.com/playlist.m3u8"

# 或提供额外的候选密钥
python auto_find_key.py "https://example.com/playlist.m3u8" \
  --keys "key1==" "key2==" "key3=="
```

**功能：**
- ✅ 自动下载和解析 M3U8
- ✅ 自动下载官方密钥
- ✅ 自动测试所有候选密钥
- ✅ 自动验证解密结果
- ✅ 显示详细的调试信息

---

### 方式 3：浏览器集成模式（最强大）

**适用场景**：想要在浏览器中自动捕获密钥

```bash
# 1. 启动本地服务器
python browser_helper.py

# 2. 浏览器访问 http://localhost:8888

# 3. 按照页面指示操作：
#    - 复制捕获脚本到视频页面的控制台
#    - 播放视频
#    - 运行 sendCapturedData()

# 4. 服务器自动处理并显示真实密钥
```

**优势：**
- ✅ 自动捕获所有 16 字节的网络请求
- ✅ 自动捕获 M3U8 URL
- ✅ 一键发送到服务器处理
- ✅ 无需手动复制粘贴

---

## 📝 详细使用教程

### 教程 1：使用 cat-catch + quick_find_key.py

这是最推荐的方式，结合了 cat-catch 的密钥捕获能力和 Python 的自动化验证。

**第一步：在浏览器中操作**

1. 打开包含视频的网页
2. 点击 cat-catch 扩展图标
3. 找到视频的 M3U8 链接，点击进入解析页面
4. 等待几秒，让 cat-catch 捕获密钥

你应该能看到类似这样的界面：
```
[M3U8 URL] https://example.com/playlist.m3u8

[寻找到疑似密钥]
▼ 下拉框中有多个 Base64 编码的密钥
  YWJjZGVmZ2hpamtsbW5vcA==
  MTIzNDU2Nzg5MGFiY2RlZg==
  ...
```

**第二步：复制信息**

1. 复制完整的 M3U8 URL
2. 点击下拉框，逐个复制所有密钥（或者用开发者工具批量获取）

**第三步：运行 Python 工具**

```bash
python quick_find_key.py
```

按提示粘贴 URL 和密钥，工具会自动：
1. 下载第一个 TS 切片
2. 使用每个密钥尝试解密
3. 验证解密结果的文件格式
4. 找到真实密钥并显示

**第四步：使用密钥下载视频**

工具会输出如何使用找到的密钥：

```bash
# 使用 N_m3u8DL-CLI
N_m3u8DL-CLI "https://example.com/playlist.m3u8" --key <密钥>

# 或使用 ffmpeg
ffmpeg -decryption_key <密钥> -i "url" -c copy output.mp4
```

---

### 教程 2：纯自动化模式

如果你不想手动操作，可以直接使用自动化工具：

```bash
# 基础用法
python auto_find_key.py "https://example.com/playlist.m3u8"
```

工具会自动：
1. 解析 M3U8 文件
2. 提取加密信息
3. 下载官方密钥
4. 生成密钥变体
5. 测试所有密钥
6. 显示真实密钥

**如果官方密钥无效，提供额外的候选密钥：**

```bash
python auto_find_key.py "https://example.com/playlist.m3u8" \
  --keys "YWJjZGVmZ2hpamtsbW5vcA==" \
         "MTIzNDU2Nzg5MGFiY2RlZg==" \
         "0123456789abcdef0123456789abcdef"
```

---

### 教程 3：浏览器集成模式

这个模式适合需要频繁处理不同视频的场景。

**步骤 1：启动服务器**

```bash
python browser_helper.py
```

看到这样的输出表示成功：
```
🚀 服务器启动成功！
📡 监听地址: http://localhost:8888

💡 请在浏览器中访问: http://localhost:8888
```

**步骤 2：浏览器配置**

1. 访问 http://localhost:8888
2. 复制页面上的 JavaScript 脚本
3. 打开视频网站
4. 按 F12 打开开发者工具
5. 切换到 Console 标签
6. 粘贴并运行脚本

**步骤 3：捕获密钥**

1. 播放视频（让浏览器加载所有资源）
2. 在控制台应该能看到：
   ```
   🔑 捕获密钥: YWJjZGVmZ2hpamtsbW5vcA==
   📋 捕获M3U8: https://example.com/playlist.m3u8
   ```
3. 运行 `sendCapturedData()`
4. 查看服务器终端，自动显示真实密钥

---

## 🔧 故障排除

### 问题 1：未找到真实密钥

**可能原因：**
- cat-catch 捕获的密钥中没有真实密钥
- 需要等待视频加载更长时间
- 密钥可能需要额外的转换

**解决方案：**
1. 在浏览器中播放视频至少 10 秒
2. 刷新 cat-catch 的 M3U8 解析页面
3. 查看是否有新的疑似密钥
4. 使用浏览器开发者工具查找 16 字节的请求：
   - F12 -> Network -> Size 列查找 16 B 的请求
   - 查看 Response 标签页的内容

### 问题 2：工具报错"未找到媒体切片"

**原因：** 提供的是主播放列表（Master Playlist）

**解决方案：**
工具会自动选择第一个子播放列表，但你也可以：
1. 在 cat-catch 中找到具体的媒体播放列表 URL
2. 使用该 URL 而不是主播放列表 URL

### 问题 3：密钥验证失败

**原因：** 解密后的数据格式无法识别

**解决方案：**
1. 检查 IV 是否正确
2. 尝试不同的密钥格式（Base64 / Hex）
3. 查看 M3U8 文件中的 `#EXT-X-KEY` 行，确认加密方法

### 问题 4：下载切片失败

**原因：** 需要特定的 HTTP 头或认证

**解决方案：**
从浏览器的开发者工具中：
1. 找到切片的请求
2. 查看 Request Headers
3. 在代码中添加这些头部（需要修改源代码）

---

## 💡 高级技巧

### 技巧 1：批量处理多个视频

创建一个文本文件 `videos.txt`：
```
https://example.com/video1/playlist.m3u8
https://example.com/video2/playlist.m3u8
https://example.com/video3/playlist.m3u8
```

批量处理脚本：
```bash
while IFS= read -r url; do
    echo "处理: $url"
    python auto_find_key.py "$url"
    echo "---"
done < videos.txt
```

### 技巧 2：从 cat-catch 批量导出密钥

在 cat-catch 的控制台运行：
```javascript
// 导出所有疑似密钥
const keys = [];
$('#maybeKey option').each(function() {
    const val = $(this).val();
    if (val !== 'tips') keys.push(val);
});
console.log(keys.join('\n'));
```

复制输出的结果，保存到 `keys.txt`，然后：
```bash
python auto_find_key.py "M3U8_URL" --keys $(cat keys.txt)
```

### 技巧 3：自动保存结果

创建一个 wrapper 脚本：
```bash
#!/bin/bash
M3U8_URL="$1"
OUTPUT_FILE="key_$(date +%Y%m%d_%H%M%S).txt"

python auto_find_key.py "$M3U8_URL" | tee "$OUTPUT_FILE"
echo "结果已保存到: $OUTPUT_FILE"
```

---

## 📚 工具对比

| 工具 | 自动化程度 | 易用性 | 功能 |
|------|-----------|--------|------|
| **quick_find_key.py** | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 配合cat-catch使用，交互式 |
| **auto_find_key.py** | ⭐⭐⭐⭐ | ⭐⭐⭐ | 命令行，全自动 |
| **browser_helper.py** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | 浏览器集成，最强大 |
| **search_real_key.py** | ⭐⭐ | ⭐⭐ | 底层API，需要编程 |

**推荐选择：**
- 🔰 新手/偶尔使用：`quick_find_key.py`
- 🔧 命令行用户：`auto_find_key.py`
- 🚀 频繁使用/开发者：`browser_helper.py`
- 💻 二次开发：`search_real_key.py`

---

## 🎯 最佳实践

1. **优先使用 cat-catch**
   - cat-catch 已经实现了密钥捕获的所有 Hook
   - 我们的工具专注于自动化验证流程
   - 两者配合使用效果最好

2. **保存找到的密钥**
   - 使用 `--output` 参数保存结果
   - 建立密钥数据库，避免重复查找

3. **网络问题**
   - 某些网站有防盗链，切片可能无法直接下载
   - 使用浏览器模式可以绕过大部分限制

4. **法律和版权**
   - 仅用于你有权访问的内容
   - 尊重版权，不要传播未授权内容

---

## 🆘 获取帮助

- 查看详细文档：`KEY_FINDER_README.md`
- 查看示例代码：`example_key_finder.py`
- 运行测试：`python test_key_finder.py`
- 查看帮助：`python auto_find_key.py --help`

---

## 🔗 相关资源

- cat-catch 项目：https://github.com/xifangczy/cat-catch
- HLS 规范：https://tools.ietf.org/html/rfc8216
- N_m3u8DL-CLI：https://github.com/nilaoda/N_m3u8DL-CLI
