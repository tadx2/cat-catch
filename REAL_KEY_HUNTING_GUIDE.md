# 真实密钥狩猎实战指南

## 📋 案例背景

**目标网站**: https://www.pianogroove.com/jazz-piano-lessons/someone-to-watch-over-me-tutorial/

**问题描述**:
- 网页包含加密的HLS视频流（M3U8格式）
- M3U8文件声明使用AES-128加密
- M3U8中提供的密钥**无法解密**视频
- 存在一个"真实密钥"，与M3U8声明的密钥完全不同

**密钥对比**:

| 类型 | Hex | Base64 |
|------|-----|--------|
| **M3U8声明的密钥** | `d0bb96929691968c979a9bd2bc97908d` | `0LuWkpaRloyXmpvSvJeQjQ==` |
| **真实密钥** | `573fc725c2b5de54361fd62c13aecf7c` | `Vz/HJcK13lQ2H9YsE67PfA==` |

---

## 🔍 分析结果

### 密钥关系分析

运行 `key-analysis.js` 的结果显示：

```
逐字节对比:
Index  | Declared | Real     | Diff  | XOR
-------|----------|----------|-------|-----
 0     | 0xd0     | 0x57     | -121 | 0x87
 1     | 0xbb     | 0x3f     | -124 | 0x84
 2     | 0x96     | 0xc7     |   49 | 0x51
 ...
```

**结论**:
- ❌ 不是XOR关系（XOR值无规律）
- ❌ 不是循环移位关系
- ❌ 不是倒序关系
- ❌ 不是字节序转换

**👉 这是两个完全独立的密钥！**

---

## 🎯 可能的真实密钥来源

根据Cat-Catch技术文档，真实密钥可能通过以下渠道获取：

### 1. **网络请求** （最可能 ⭐⭐⭐⭐⭐）
- 专门的API接口返回真实密钥
- 初始化配置API返回的JSON中嵌入密钥
- 通过特殊的密钥服务器获取

**特征**:
- 16字节的ArrayBuffer响应
- 24字符Base64文本响应
- JSON中的密钥字段

**拦截点**:
- `XMLHttpRequest`
- `fetch()`

---

### 2. **页面配置数据** （很可能 ⭐⭐⭐⭐）
- 嵌入在HTML的`<script>`标签中
- 全局JavaScript变量（如 `window.videoConfig`）
- JSON-LD或其他元数据格式

**示例**:
```javascript
// 可能的形式1: 全局变量
window.videoConfig = {
    key: "Vz/HJcK13lQ2H9YsE67PfA==",
    // 或
    key: [0x57, 0x3f, 0xc7, 0x25, ...]
};

// 可能的形式2: Base64编码在数据属性中
<div data-key="Vz/HJcK13lQ2H9YsE67PfA=="></div>
```

**拦截点**:
- `JSON.parse()`
- `atob()` (Base64解码)

---

### 3. **动态生成** （可能 ⭐⭐⭐）
- JavaScript代码中计算生成密钥
- 从用户信息、时间戳等派生

**示例**:
```javascript
function generateKey(seed) {
    const hash = CryptoJS.SHA256(seed);
    return hash.slice(0, 16);
}
```

**拦截点**:
- `Uint8Array` 构造
- `CryptoJS` 或其他加密库的调用

---

### 4. **视频播放器库内置** （较少 ⭐⭐）
- HLS.js、Video.js等播放器的配置
- 播放器初始化时传入密钥

**拦截点**:
- 播放器初始化函数
- `Hls.xhrSetup` 回调

---

## 🛠️ 实战操作步骤

### 第一步：准备工作

1. **打开目标网页**
   ```
   https://www.pianogroove.com/jazz-piano-lessons/someone-to-watch-over-me-tutorial/
   ```

2. **打开浏览器开发者工具**
   - Windows/Linux: `F12` 或 `Ctrl+Shift+I`
   - macOS: `Cmd+Option+I`

3. **注入拦截脚本**
   - 将 `real-key-interceptor.js` 的内容复制到Console中
   - 按Enter执行

   你会看到：
   ```
   [Real Key Interceptor] 密钥拦截器已启动
   [Info] 基于Cat-Catch技术原理
   [+] 拦截 XMLHttpRequest
   [+] 拦截 Fetch API
   [+] 拦截 Uint8Array
   [+] 拦截 atob (Base64解码)
   [+] 拦截 JSON.parse
   [+] 监控M3U8请求
   [+] 监控window对象上的加密库

   等待密钥捕获...
   ```

---

### 第二步：触发密钥加载

1. **刷新页面**（如果已注入脚本后）
   - 这样可以捕获初始化时的所有请求

2. **播放视频**
   - 点击视频播放按钮
   - 等待视频开始加载

3. **观察控制台输出**

---

### 第三步：识别真实密钥

#### 方式A: 自动识别

拦截脚本会自动标记真实密钥：

```
[🔑 密钥捕获] 来源: Fetch API (Base64 text) - https://...
  Hex:    573fc725c2b5de54361fd62c13aecf7c
  Base64: Vz/HJcK13lQ2H9YsE67PfA==
  Buffer: ArrayBuffer(16)
  ✅ 这是真实密钥！
```

#### 方式B: 手动验证

如果捕获到多个密钥，使用以下命令查看所有：

```javascript
RealKeyInterceptor.showAll();
```

输出示例：
```
[所有捕获的密钥] 共 3 个
1. Hex:    d0bb96929691968c979a9bd2bc97908d
   Base64: 0LuWkpaRloyXmpvSvJeQjQ==

2. Hex:    573fc725c2b5de54361fd62c13aecf7c
   Base64: Vz/HJcK13lQ2H9YsE67PfA==
   ✅ 真实密钥

3. Hex:    66747970697...
   Base64: ZnR5cGlz...
```

---

### 第四步：分析密钥来源

查看密钥的来源信息，例如：

```
[🔑 密钥捕获] 来源: atob解码 - Base64: Vz/HJcK13lQ2H9YsE67PfA==
```

**来源分析**:
- `XMLHttpRequest` → API请求返回
- `Fetch API` → 现代API请求
- `atob解码` → JavaScript代码中Base64解码
- `JSON数组` → JSON配置中的数组格式
- `Uint8Array构造` → 代码中直接创建

---

### 第五步：深入分析（可选）

#### 查找密钥的完整调用栈

修改拦截脚本，添加调用栈追踪：

```javascript
// 在 captureKey 函数中添加
console.trace('密钥创建调用栈');
```

这会显示：
```
密钥创建调用栈
    at captureKey (VM123:45)
    at atob (VM123:156)
    at initPlayer (player.js:234)
    at loadVideo (main.js:89)
    ...
```

#### 查看网络请求

1. 切换到 **Network** 标签页
2. 过滤请求类型：
   - `Fetch/XHR` - 查看API请求
   - `Media` - 查看M3U8和TS切片
3. 查找可疑的密钥请求：
   - URL包含 `key`、`token`、`auth`
   - 响应大小为16字节或24字节
   - Content-Type为 `application/octet-stream` 或 `text/plain`

#### 搜索JavaScript代码

在 **Sources** 标签页中：

1. 按 `Ctrl+Shift+F` 打开全局搜索
2. 搜索关键词：
   - `Vz/HJcK13lQ2H9YsE67PfA==` （真实密钥的Base64）
   - `573fc725c2b5de54361fd62c` （真实密钥的Hex）
   - `decrypt`
   - `AES`
   - `.key`
   - `expandKey`

---

## 📊 常见场景分析

### 场景1: API返回JSON配置

**请求**:
```http
GET /api/video/config?id=12345
```

**响应**:
```json
{
  "stream_url": "https://example.com/video.m3u8",
  "encryption": {
    "method": "AES-128",
    "key": "Vz/HJcK13lQ2H9YsE67PfA==",
    "iv": "00000000000000000000000000000000"
  }
}
```

**拦截到的位置**: `JSON.parse` → `JSON Base64字符串`

---

### 场景2: 专用密钥接口

**请求**:
```http
GET /get-video-key?video=tutorial-123&signature=abc...
```

**响应** (ArrayBuffer, 16字节):
```
57 3f c7 25 c2 b5 de 54 36 1f d6 2c 13 ae cf 7c
```

**拦截到的位置**: `Fetch API (16 bytes)`

---

### 场景3: Base64编码在HTML中

**HTML**:
```html
<video data-key="Vz/HJcK13lQ2H9YsE67PfA=="></video>
```

**JavaScript**:
```javascript
const videoElement = document.querySelector('video');
const keyBase64 = videoElement.dataset.key;
const keyBuffer = atob(keyBase64); // 🎯 在这里被拦截
```

**拦截到的位置**: `atob解码`

---

### 场景4: 数组格式在脚本中

**JavaScript**:
```javascript
const realKey = new Uint8Array([
    0x57, 0x3f, 0xc7, 0x25, 0xc2, 0xb5, 0xde, 0x54,
    0x36, 0x1f, 0xd6, 0x2c, 0x13, 0xae, 0xcf, 0x7c
]); // 🎯 在这里被拦截
```

**拦截到的位置**: `Uint8Array 构造`

---

## 🚨 故障排查

### 问题1: 没有捕获到任何密钥

**可能原因**:
1. 脚本注入时机太晚
2. 密钥在iframe中加载
3. 使用了WebAssembly生成密钥

**解决方案**:
1. 刷新页面后立即注入脚本（在播放视频之前）
2. 检查是否有iframe：
   ```javascript
   document.querySelectorAll('iframe').forEach(iframe => {
       console.log(iframe.src);
   });
   ```
3. 查看是否加载了.wasm文件（Network标签页）

---

### 问题2: 捕获到太多密钥（误报）

**过滤策略**:
1. 排除全零密钥：`00000000000000000000000000000000`
2. 排除ftyp头部：以`66747970`开头
3. 只关注Base64格式：24字符且以`==`结尾

**手动测试密钥**:
```javascript
RealKeyInterceptor.testKey("Vz/HJcK13lQ2H9YsE67PfA==");
```

---

### 问题3: 拦截脚本被网站检测

**症状**:
- 控制台显示错误
- 视频无法播放
- 页面提示"请关闭开发者工具"

**对策**:
1. 使用浏览器扩展注入脚本（在页面脚本执行前）
2. 使用代理修改响应头禁用CSP
3. 使用无痕模式 + 禁用扩展

---

### 问题4: 无法确定哪个是真实密钥

**验证方法**:

#### 方法A: 下载切片测试解密

```javascript
async function testDecryption(keyBase64) {
    // 1. 下载第一个TS切片
    const tsUrl = 'https://example.com/segment0.ts';
    const encrypted = await fetch(tsUrl).then(r => r.arrayBuffer());

    // 2. 准备密钥和IV
    const keyBuffer = atob(keyBase64);
    const key = new Uint8Array(16);
    for (let i = 0; i < 16; i++) {
        key[i] = keyBuffer.charCodeAt(i);
    }
    const iv = new Uint8Array([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]);

    // 3. 使用Web Crypto API解密
    const cryptoKey = await crypto.subtle.importKey(
        'raw',
        key,
        { name: 'AES-CBC' },
        false,
        ['decrypt']
    );

    const decrypted = await crypto.subtle.decrypt(
        { name: 'AES-CBC', iv: iv },
        cryptoKey,
        encrypted
    );

    // 4. 检查解密结果
    const view = new DataView(decrypted);

    // 检测TS文件头（0x47）
    if (view.getUint8(0) === 0x47) {
        console.log('✅ 解密成功！这是正确的密钥！');
        return true;
    }

    // 检测fmp4文件头（ftyp）
    const magic = String.fromCharCode(
        view.getUint8(4),
        view.getUint8(5),
        view.getUint8(6),
        view.getUint8(7)
    );
    if (magic === 'ftyp') {
        console.log('✅ 解密成功！这是正确的密钥！');
        return true;
    }

    console.log('❌ 解密失败，这不是正确的密钥');
    return false;
}

// 使用示例
testDecryption('Vz/HJcK13lQ2H9YsE67PfA==');
testDecryption('0LuWkpaRloyXmpvSvJeQjQ==');
```

#### 方法B: 查看控制台错误

播放视频时，如果密钥错误，HLS.js等播放器会输出错误：

```
[hls.js] decrypt error
[hls.js] Invalid key for AES decryption
```

正确的密钥不会产生这些错误。

---

## 🎓 进阶技巧

### 技巧1: 持久化监控

在页面加载前注入脚本，使用浏览器扩展：

**manifest.json**:
```json
{
  "content_scripts": [
    {
      "matches": ["*://www.pianogroove.com/*"],
      "js": ["real-key-interceptor.js"],
      "run_at": "document_start",
      "all_frames": true
    }
  ]
}
```

---

### 技巧2: 自动化测试

编写脚本自动测试所有捕获的密钥：

```javascript
async function findRealKey() {
    const keys = Array.from(RealKeyInterceptor.capturedKeys);
    const testUrl = 'https://example.com/segment0.ts';

    for (const keyHex of keys) {
        const keyBase64 = hexToBase64(keyHex);
        console.log('测试密钥:', keyBase64);

        const isValid = await testDecryption(keyBase64, testUrl);
        if (isValid) {
            console.log('🎉 找到真实密钥:', keyBase64);
            return keyBase64;
        }
    }

    console.log('❌ 未找到有效密钥');
    return null;
}

findRealKey();
```

---

### 技巧3: 网络流量分析

使用Charles、Fiddler或Wireshark：

1. **配置代理**
   - Charles: Proxy → SSL Proxying Settings
   - 添加域名: `*.pianogroove.com`

2. **过滤关键请求**
   - 响应大小 = 16字节
   - Content-Type: `application/octet-stream`
   - URL包含 `key`、`token`

3. **查看请求/响应**
   - 右键 → Copy Response → Hex
   - 转换为Base64验证

---

### 技巧4: 逆向JavaScript

使用Chrome DevTools的代码覆盖率功能：

1. **打开Coverage**
   - `Ctrl+Shift+P` → 输入 "Coverage" → Show Coverage

2. **录制并播放视频**

3. **查看未执行的代码**
   - 红色部分 = 未执行
   - 蓝色部分 = 已执行 ← 密钥相关代码通常在这里

4. **在已执行代码中搜索密钥关键词**

---

## 📈 成功案例分析

### 案例：PianoGroove.com

**发现过程**（推测）:

1. **注入拦截脚本** → 监控所有API调用

2. **播放视频** → 触发初始化

3. **捕获到密钥** → 来源：`atob解码`

   ```
   [🔑 密钥捕获] 来源: atob解码 - Base64: Vz/HJcK13lQ2H9YsE67PfA==
     Hex:    573fc725c2b5de54361fd62c13aecf7c
     Base64: Vz/HJcK13lQ2H9YsE67PfA==
     ✅ 这是真实密钥！
   ```

4. **追踪调用栈** → 发现在播放器初始化代码中

   ```javascript
   // 可能的实现
   function initPlayer(config) {
       const realKey = atob(config.encryption.realKey); // ← 在这里被拦截
       // ...
   }
   ```

5. **验证** → 下载切片，使用真实密钥解密成功

**关键要素**:
- ✅ 使用Base64编码存储密钥
- ✅ 在JavaScript代码中解码
- ✅ M3U8中的密钥是诱饵

---

## 🎯 总结

### 成功要素

1. ✅ **全面拦截** - 覆盖所有可能的API
2. ✅ **早期注入** - 在页面加载前就注入脚本
3. ✅ **格式识别** - 自动识别Hex、Base64、ArrayBuffer
4. ✅ **智能过滤** - 排除误报（全零、ftyp等）
5. ✅ **实战验证** - 通过解密测试确认

### 适用场景

- ✅ M3U8声明的密钥无法解密
- ✅ 密钥通过JavaScript传递
- ✅ 密钥来自API或配置
- ✅ 需要找出"真正"的解密密钥

### 不适用场景

- ❌ 密钥在WebAssembly中生成
- ❌ 密钥通过原生代码（App）传递
- ❌ 使用自定义加密算法（非标准AES）
- ❌ 密钥动态生成且有服务器验证

---

## 📚 相关资源

- **Cat-Catch项目**: https://github.com/xifangczy/cat-catch
- **技术文档**: `REAL_KEY_EXTRACTION_GUIDE.md`
- **拦截脚本**: `real-key-interceptor.js`
- **分析脚本**: `key-analysis.js`

---

## ⚖️ 免责声明

本指南仅用于**技术学习和研究目的**。请遵守：

1. ✅ 只分析自己拥有版权或已获授权的内容
2. ✅ 仅在合法范围内使用技术
3. ❌ 不得用于下载受版权保护的内容
4. ❌ 不得用于商业目的或侵权行为

使用本指南中的技术需**自行承担法律责任**。

---

**文档版本**: v1.0
**更新日期**: 2025-11-11
**作者**: Based on Cat-Catch Project

---

## 🔧 快速开始检查清单

- [ ] 打开目标网页
- [ ] 打开开发者工具（F12）
- [ ] 复制并运行 `real-key-interceptor.js`
- [ ] 刷新页面（可选但推荐）
- [ ] 播放视频
- [ ] 观察控制台输出
- [ ] 找到标记 ✅ 的真实密钥
- [ ] （可选）使用 `testDecryption()` 验证
- [ ] （可选）分析调用栈找出密钥来源

**祝你狩猎成功！🎉**
