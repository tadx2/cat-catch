/**
 * Real Key Interceptor - 基于Cat-Catch原理的密钥拦截脚本
 *
 * 使用方法：
 * 1. 打开目标网页：https://www.pianogroove.com/jazz-piano-lessons/someone-to-watch-over-me-tutorial/
 * 2. 打开浏览器开发者工具（F12）
 * 3. 在Console标签页中粘贴并运行此脚本
 * 4. 播放视频
 * 5. 查看控制台输出的密钥信息
 */

(function() {
    'use strict';

    console.log('%c[Real Key Interceptor] 密钥拦截器已启动', 'color: #00ff00; font-weight: bold; font-size: 14px');
    console.log('%c[Info] 基于Cat-Catch技术原理', 'color: #00aaff');

    // 存储捕获的所有密钥
    const capturedKeys = new Set();

    // 辅助函数：ArrayBuffer转Hex
    function arrayBufferToHex(buffer) {
        const view = new Uint8Array(buffer);
        return Array.from(view)
            .map(b => b.toString(16).padStart(2, '0'))
            .join('');
    }

    // 辅助函数：ArrayBuffer转Base64
    function arrayBufferToBase64(buffer) {
        const view = new Uint8Array(buffer);
        const binaryString = String.fromCharCode.apply(null, view);
        return btoa(binaryString);
    }

    // 辅助函数：验证和记录密钥
    function captureKey(keyBuffer, source) {
        if (!keyBuffer || keyBuffer.byteLength !== 16) {
            return;
        }

        const hex = arrayBufferToHex(keyBuffer);

        // 过滤全零密钥
        if (hex === '00000000000000000000000000000000') {
            return;
        }

        // 过滤ftyp头部（常见误判）
        if (hex.startsWith('66747970')) {
            return;
        }

        if (!capturedKeys.has(hex)) {
            capturedKeys.add(hex);
            const base64 = arrayBufferToBase64(keyBuffer);

            console.log('%c[🔑 密钥捕获] 来源: ' + source, 'color: #ff00ff; font-weight: bold');
            console.log('  Hex:    ' + hex);
            console.log('  Base64: ' + base64);
            console.log('  Buffer:', keyBuffer);

            // 特别标记可能的真实密钥
            if (base64 === 'Vz/HJcK13lQ2H9YsE67PfA==') {
                console.log('%c  ✅ 这是真实密钥！', 'color: #00ff00; font-weight: bold; font-size: 16px');
            }
        }
    }

    // ==================== 1. XMLHttpRequest 拦截 ====================
    console.log('[+] 拦截 XMLHttpRequest');

    const _XMLHttpRequestOpen = XMLHttpRequest.prototype.open;
    const _XMLHttpRequestSend = XMLHttpRequest.prototype.send;

    XMLHttpRequest.prototype.open = function(method, url) {
        this._url = url;
        return _XMLHttpRequestOpen.apply(this, arguments);
    };

    XMLHttpRequest.prototype.send = function() {
        this.addEventListener('readystatechange', function() {
            if (this.readyState !== 4) return;

            const url = this._url || '';

            // 捕获ArrayBuffer响应
            if (this.responseType === 'arraybuffer' && this.response) {
                if (this.response.byteLength === 16) {
                    captureKey(this.response, 'XMLHttpRequest (16 bytes) - ' + url);
                } else if (this.response.byteLength === 32) {
                    captureKey(this.response.slice(0, 16), 'XMLHttpRequest (32 bytes, first 16) - ' + url);
                }
            }

            // 捕获Base64文本响应
            if (this.responseType === 'text' || this.responseType === '') {
                const text = this.responseText;
                if (text && text.length === 24 && text.slice(-2) === '==') {
                    console.log('[📝 Base64检测] 发现24字符Base64: ' + text + ' from ' + url);
                    try {
                        const decoded = atob(text);
                        const buffer = new Uint8Array(16);
                        for (let i = 0; i < 16; i++) {
                            buffer[i] = decoded.charCodeAt(i);
                        }
                        captureKey(buffer.buffer, 'XMLHttpRequest (Base64 text) - ' + url);
                    } catch (e) {}
                }
            }
        });

        return _XMLHttpRequestSend.apply(this, arguments);
    };

    // ==================== 2. Fetch API 拦截 ====================
    console.log('[+] 拦截 Fetch API');

    const _fetch = window.fetch;

    window.fetch = async function(input, init) {
        const url = typeof input === 'string' ? input : input.url;

        const response = await _fetch.apply(this, arguments);
        const clonedResponse = response.clone();

        // 尝试读取为ArrayBuffer
        try {
            const arrayBuffer = await clonedResponse.arrayBuffer();

            if (arrayBuffer.byteLength === 16) {
                captureKey(arrayBuffer, 'Fetch API (16 bytes) - ' + url);
            } else if (arrayBuffer.byteLength === 32) {
                captureKey(arrayBuffer.slice(0, 16), 'Fetch API (32 bytes, first 16) - ' + url);
            } else {
                // 尝试读取为文本
                const textResponse = response.clone();
                const text = await textResponse.text();
                if (text.length === 24 && text.slice(-2) === '==') {
                    console.log('[📝 Base64检测] 发现24字符Base64: ' + text + ' from ' + url);
                    try {
                        const decoded = atob(text);
                        const buffer = new Uint8Array(16);
                        for (let i = 0; i < 16; i++) {
                            buffer[i] = decoded.charCodeAt(i);
                        }
                        captureKey(buffer.buffer, 'Fetch API (Base64 text) - ' + url);
                    } catch (e) {}
                }
            }
        } catch (e) {
            // 不是二进制数据，忽略
        }

        return response;
    };

    // ==================== 3. Uint8Array 拦截 ====================
    console.log('[+] 拦截 Uint8Array');

    const _Uint8Array = Uint8Array;

    window.Uint8Array = new Proxy(_Uint8Array, {
        construct(target, args) {
            const instance = new target(...args);

            if (instance.buffer.byteLength === 16) {
                captureKey(instance.buffer, 'Uint8Array 构造');
            }

            return instance;
        }
    });

    // 拷贝所有静态属性
    Object.setPrototypeOf(window.Uint8Array, _Uint8Array);
    Object.setPrototypeOf(window.Uint8Array.prototype, _Uint8Array.prototype);

    // ==================== 4. Base64 解码拦截 ====================
    console.log('[+] 拦截 atob (Base64解码)');

    const _atob = window.atob;

    window.atob = function(base64) {
        const decoded = _atob.apply(this, arguments);

        // 检测24字符Base64（16字节）
        if (base64.length === 24 && base64.slice(-2) === '==') {
            console.log('[📝 atob调用] Base64: ' + base64);

            if (decoded.length === 16) {
                const buffer = new _Uint8Array(16);
                for (let i = 0; i < 16; i++) {
                    buffer[i] = decoded.charCodeAt(i);
                }
                captureKey(buffer.buffer, 'atob解码 - Base64: ' + base64);
            }
        }

        return decoded;
    };

    // ==================== 5. JSON.parse 拦截 ====================
    console.log('[+] 拦截 JSON.parse');

    const _JSONparse = JSON.parse;

    window.JSON.parse = function() {
        const data = _JSONparse.apply(this, arguments);

        // 递归查找密钥
        function findKeys(obj, path = '') {
            if (!obj || typeof obj !== 'object') return;

            // 检测16元素数字数组
            if (Array.isArray(obj) && obj.length === 16) {
                const isKey = obj.every(v => typeof v === 'number' && v >= 0 && v <= 255);
                if (isKey) {
                    const buffer = new _Uint8Array(obj);
                    captureKey(buffer.buffer, 'JSON数组 - Path: ' + path);
                }
            }

            // 检测32字符Hex字符串
            if (typeof obj === 'string' && obj.length === 32 && /^[0-9a-fA-F]{32}$/.test(obj)) {
                console.log('[📝 Hex检测] 发现32字符Hex: ' + obj + ' at ' + path);
                const buffer = new _Uint8Array(16);
                for (let i = 0; i < 16; i++) {
                    buffer[i] = parseInt(obj.substr(i * 2, 2), 16);
                }
                captureKey(buffer.buffer, 'JSON Hex字符串 - Path: ' + path);
            }

            // 检测24字符Base64
            if (typeof obj === 'string' && obj.length === 24 && obj.slice(-2) === '==') {
                console.log('[📝 Base64检测] 发现Base64: ' + obj + ' at ' + path);
                try {
                    const decoded = _atob(obj);
                    if (decoded.length === 16) {
                        const buffer = new _Uint8Array(16);
                        for (let i = 0; i < 16; i++) {
                            buffer[i] = decoded.charCodeAt(i);
                        }
                        captureKey(buffer.buffer, 'JSON Base64字符串 - Path: ' + path);
                    }
                } catch (e) {}
            }

            // 递归处理
            if (Array.isArray(obj)) {
                obj.forEach((item, index) => findKeys(item, path + '[' + index + ']'));
            } else if (typeof obj === 'object') {
                Object.keys(obj).forEach(key => findKeys(obj[key], path + '.' + key));
            }
        }

        findKeys(data);
        return data;
    };

    // ==================== 6. 监控M3U8请求 ====================
    console.log('[+] 监控M3U8请求');

    // 添加额外的Fetch拦截来显示M3U8内容
    const originalFetchForM3U8 = window.fetch;
    window.fetch = async function(input, init) {
        const url = typeof input === 'string' ? input : input.url;

        const response = await originalFetchForM3U8.apply(this, arguments);

        // 检测M3U8文件
        if (url.includes('.m3u8') || url.includes('master') || url.includes('playlist')) {
            console.log('%c[📺 M3U8检测] 发现M3U8请求', 'color: #ffaa00; font-weight: bold');
            console.log('  URL: ' + url);

            try {
                const clonedResponse = response.clone();
                const text = await clonedResponse.text();

                // 查找 EXT-X-KEY
                const keyMatch = text.match(/#EXT-X-KEY:([^\n]+)/g);
                if (keyMatch) {
                    console.log('%c[🔐 M3U8密钥标签]', 'color: #ff6600; font-weight: bold');
                    keyMatch.forEach(match => {
                        console.log('  ' + match);

                        // 提取URI
                        const uriMatch = match.match(/URI="([^"]+)"/);
                        if (uriMatch) {
                            const keyUri = uriMatch[1];
                            console.log('  密钥URI: ' + keyUri);

                            // 尝试下载密钥
                            fetch(keyUri)
                                .then(r => r.arrayBuffer())
                                .then(buffer => {
                                    if (buffer.byteLength === 16) {
                                        captureKey(buffer, 'M3U8 EXT-X-KEY URI: ' + keyUri);
                                    }
                                })
                                .catch(e => console.log('  下载密钥失败:', e.message));
                        }
                    });
                }
            } catch (e) {}
        }

        return response;
    };

    // ==================== 7. 监控crypto-js或其他加密库 ====================
    console.log('[+] 监控window对象上的加密库');

    // 监控CryptoJS（如果存在）
    const checkCryptoJS = setInterval(() => {
        if (window.CryptoJS) {
            console.log('[🔐 检测到CryptoJS库]');

            // 拦截AES解密
            if (window.CryptoJS.AES && window.CryptoJS.AES.decrypt) {
                const _aesDecrypt = window.CryptoJS.AES.decrypt;
                window.CryptoJS.AES.decrypt = function(ciphertext, key) {
                    console.log('[🔓 CryptoJS.AES.decrypt 调用]');
                    console.log('  密钥:', key);

                    // 如果key是WordArray，尝试提取
                    if (key && key.words) {
                        const buffer = new ArrayBuffer(16);
                        const view = new DataView(buffer);
                        for (let i = 0; i < 4; i++) {
                            view.setInt32(i * 4, key.words[i], false);
                        }
                        captureKey(buffer, 'CryptoJS.AES.decrypt 密钥参数');
                    }

                    return _aesDecrypt.apply(this, arguments);
                };
            }

            clearInterval(checkCryptoJS);
        }
    }, 100);

    setTimeout(() => clearInterval(checkCryptoJS), 10000);

    // ==================== 8. 输出帮助信息 ====================
    console.log('\n%c[使用说明]', 'color: #00ff00; font-weight: bold; font-size: 14px');
    console.log('1. 播放视频');
    console.log('2. 观察控制台输出的密钥信息');
    console.log('3. 查找标记为 ✅ 的真实密钥');
    console.log('\n%c[已知信息]', 'color: #00aaff; font-weight: bold');
    console.log('M3U8声明的密钥 (Hex):    d0bb96929691968c979a9bd2bc97908d');
    console.log('M3U8声明的密钥 (Base64): 0LuWkpaRloyXmpvSvJeQjQ==');
    console.log('真实密钥 (Base64):       Vz/HJcK13lQ2H9YsE67PfA==');
    console.log('\n等待密钥捕获...\n');

    // ==================== 9. 提供手动工具函数 ====================
    window.RealKeyInterceptor = {
        capturedKeys: capturedKeys,

        // 手动添加密钥进行验证
        testKey: function(keyInput) {
            let buffer;

            // Hex格式
            if (typeof keyInput === 'string' && keyInput.length === 32 && /^[0-9a-fA-F]{32}$/.test(keyInput)) {
                buffer = new Uint8Array(16);
                for (let i = 0; i < 16; i++) {
                    buffer[i] = parseInt(keyInput.substr(i * 2, 2), 16);
                }
            }
            // Base64格式
            else if (typeof keyInput === 'string' && keyInput.length === 24 && keyInput.slice(-2) === '==') {
                const decoded = atob(keyInput);
                buffer = new Uint8Array(16);
                for (let i = 0; i < 16; i++) {
                    buffer[i] = decoded.charCodeAt(i);
                }
            }
            // ArrayBuffer
            else if (keyInput instanceof ArrayBuffer) {
                buffer = new Uint8Array(keyInput);
            }
            else {
                console.error('无效的密钥格式。支持: Hex(32字符), Base64(24字符), ArrayBuffer(16字节)');
                return;
            }

            captureKey(buffer.buffer, '手动测试');
        },

        // 显示所有捕获的密钥
        showAll: function() {
            console.log('%c[所有捕获的密钥] 共 ' + capturedKeys.size + ' 个', 'color: #ff00ff; font-weight: bold');
            let index = 1;
            capturedKeys.forEach(hex => {
                const buffer = new Uint8Array(16);
                for (let i = 0; i < 16; i++) {
                    buffer[i] = parseInt(hex.substr(i * 2, 2), 16);
                }
                const base64 = arrayBufferToBase64(buffer.buffer);
                console.log(index + '. Hex:    ' + hex);
                console.log('   Base64: ' + base64);
                if (base64 === 'Vz/HJcK13lQ2H9YsE67PfA==') {
                    console.log('   ✅ 真实密钥');
                }
                index++;
            });
        },

        // 清空捕获列表
        clear: function() {
            capturedKeys.clear();
            console.log('[已清空捕获列表]');
        }
    };

    console.log('\n%c[辅助函数]', 'color: #00ff00; font-weight: bold');
    console.log('RealKeyInterceptor.testKey("d0bb96929691968c979a9bd2bc97908d") - 测试密钥');
    console.log('RealKeyInterceptor.showAll() - 显示所有捕获的密钥');
    console.log('RealKeyInterceptor.clear() - 清空捕获列表');

})();
