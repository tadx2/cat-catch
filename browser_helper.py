#!/usr/bin/env python3
"""
浏览器密钥捕获助手

运行本地服务器，接收浏览器发送的密钥和视频URL，自动查找真实密钥

使用方法：
1. 运行此脚本启动服务器
2. 在浏览器中打开视频页面
3. 在浏览器控制台运行捕获脚本
4. 服务器自动处理并显示结果
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import threading
import time
from urllib.parse import parse_qs, urlparse
from auto_find_key import AutoKeyFinder
import base64


class KeyCaptureHandler(BaseHTTPRequestHandler):
    """处理浏览器发来的密钥捕获请求"""

    captured_data = []  # 存储捕获的数据

    def log_message(self, format, *args):
        """自定义日志格式"""
        pass  # 静默日志

    def do_OPTIONS(self):
        """处理CORS预检请求"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_POST(self):
        """处理POST请求（接收捕获的密钥）"""
        if self.path == '/capture':
            try:
                # 读取请求体
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))

                # 保存捕获的数据
                self.captured_data.append(data)

                print(f"\n📨 收到浏览器数据:")
                print(f"   页面URL: {data.get('pageUrl', 'N/A')}")
                print(f"   M3U8 URL: {data.get('m3u8Url', 'N/A')}")
                print(f"   捕获的密钥数量: {len(data.get('keys', []))}")

                # 返回成功响应
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()

                response = {
                    'status': 'success',
                    'message': 'Data received successfully'
                }
                self.wfile.write(json.dumps(response).encode('utf-8'))

            except Exception as e:
                print(f"✗ 处理请求失败: {e}")
                self.send_response(500)
                self.end_headers()

        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        """处理GET请求（返回捕获脚本）"""
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            html = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>HLS Key Capture Helper</title>
    <style>
        body {
            font-family: 'Courier New', monospace;
            max-width: 1200px;
            margin: 50px auto;
            padding: 20px;
            background: #1e1e1e;
            color: #d4d4d4;
        }
        h1 { color: #4ec9b0; }
        h2 { color: #569cd6; margin-top: 30px; }
        .box {
            background: #2d2d2d;
            border: 1px solid #3e3e3e;
            border-radius: 5px;
            padding: 20px;
            margin: 20px 0;
        }
        .step {
            margin: 15px 0;
            padding-left: 30px;
        }
        code {
            background: #1e1e1e;
            padding: 2px 6px;
            border-radius: 3px;
            color: #ce9178;
        }
        pre {
            background: #1e1e1e;
            padding: 15px;
            border-radius: 5px;
            overflow-x: auto;
            border-left: 3px solid #4ec9b0;
        }
        .success { color: #4ec9b0; }
        .warning { color: #dcdcaa; }
        .error { color: #f48771; }
        button {
            background: #0e639c;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
        }
        button:hover {
            background: #1177bb;
        }
        #status {
            margin-top: 20px;
            padding: 15px;
            border-radius: 5px;
            display: none;
        }
        .info { background: #264f78; border-left: 3px solid #569cd6; }
    </style>
</head>
<body>
    <h1>🔑 HLS 密钥捕获助手</h1>
    <div class="box">
        <p class="success">✓ 服务器运行中，监听端口 8888</p>
    </div>

    <h2>📋 使用步骤</h2>

    <div class="box">
        <div class="step">
            <strong>步骤 1:</strong> 在浏览器中打开需要下载的视频页面
        </div>

        <div class="step">
            <strong>步骤 2:</strong> 按 <code>F12</code> 打开开发者工具，切换到 <code>Console</code> 标签
        </div>

        <div class="step">
            <strong>步骤 3:</strong> 复制下面的脚本到控制台运行：
            <button onclick="copyScript()">📋 复制脚本</button>
            <pre id="captureScript">// HLS 密钥捕获脚本
(function() {
    const SERVER = 'http://localhost:8888';
    const keys = new Set();
    const m3u8Urls = new Set();

    // Hook XMLHttpRequest
    const _open = XMLHttpRequest.prototype.open;
    XMLHttpRequest.prototype.open = function(method, url) {
        this._url = url;
        return _open.apply(this, arguments);
    };

    const _send = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.send = function() {
        this.addEventListener('load', function() {
            // 捕获M3U8
            if (this._url && this._url.includes('.m3u8')) {
                m3u8Urls.add(this._url);
                console.log('📋 捕获M3U8:', this._url);
            }
            // 捕获16字节密钥
            if (this.response instanceof ArrayBuffer) {
                if (this.response.byteLength === 16) {
                    const key = btoa(String.fromCharCode(...new Uint8Array(this.response)));
                    if (!keys.has(key)) {
                        keys.add(key);
                        console.log('🔑 捕获密钥:', key);
                    }
                }
            }
        });
        return _send.apply(this, arguments);
    };

    // Hook fetch
    const _fetch = window.fetch;
    window.fetch = function(url, options) {
        return _fetch.apply(this, arguments).then(response => {
            if (url.includes('.m3u8')) {
                m3u8Urls.add(url);
                console.log('📋 捕获M3U8:', url);
            }
            return response.clone().arrayBuffer().then(buffer => {
                if (buffer.byteLength === 16) {
                    const key = btoa(String.fromCharCode(...new Uint8Array(buffer)));
                    if (!keys.has(key)) {
                        keys.add(key);
                        console.log('🔑 捕获密钥:', key);
                    }
                }
                return response;
            }).catch(() => response);
        });
    };

    // 发送捕获的数据
    window.sendCapturedData = function() {
        const data = {
            pageUrl: window.location.href,
            m3u8Url: Array.from(m3u8Urls)[0] || '',
            keys: Array.from(keys)
        };

        console.log('📤 发送数据到服务器...');
        fetch(SERVER + '/capture', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        })
        .then(r => r.json())
        .then(result => {
            console.log('✓ 发送成功！请查看服务器终端');
        })
        .catch(err => {
            console.error('✗ 发送失败:', err);
        });
    };

    console.log('%c🔑 密钥捕获脚本已激活', 'color: #4ec9b0; font-size: 16px; font-weight: bold;');
    console.log('播放视频后，运行 sendCapturedData() 发送数据');
})();
</pre>
        </div>

        <div class="step">
            <strong>步骤 4:</strong> 播放视频（让浏览器加载所有资源）
        </div>

        <div class="step">
            <strong>步骤 5:</strong> 在控制台运行：
            <pre>sendCapturedData()</pre>
        </div>

        <div class="step">
            <strong>步骤 6:</strong> 查看本程序的终端输出，获取真实密钥
        </div>
    </div>

    <h2>💡 提示</h2>
    <div class="box">
        <ul>
            <li>确保视频已经开始播放，这样才能捕获到密钥</li>
            <li>如果视频使用了加密，你应该能在控制台看到 "🔑 捕获密钥" 的提示</li>
            <li>某些网站可能需要刷新页面后立即运行脚本</li>
            <li>如果自动捕获失败，可以手动提供密钥URL</li>
        </ul>
    </div>

    <script>
    function copyScript() {
        const script = document.getElementById('captureScript').textContent;
        navigator.clipboard.writeText(script).then(() => {
            alert('✓ 脚本已复制到剪贴板！');
        });
    }
    </script>
</body>
</html>
            """

            self.wfile.write(html.encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()


def process_captured_data(data):
    """处理捕获的数据并查找真实密钥"""
    print("\n" + "="*60)
    print("开始处理捕获的数据...")
    print("="*60 + "\n")

    m3u8_url = data.get('m3u8Url')
    keys = data.get('keys', [])

    if not m3u8_url:
        print("❌ 错误：未找到M3U8 URL")
        print("   请确保视频已经加载\n")
        return

    print(f"📋 M3U8 URL: {m3u8_url}")
    print(f"🔑 捕获的密钥数量: {len(keys)}\n")

    # 创建自动查找器
    finder = AutoKeyFinder(m3u8_url, extra_keys=keys)

    # 运行查找
    result = finder.run()

    if result:
        real_key, info = result
        print("\n" + "="*60)
        print("✅ 查找完成！真实密钥如下：")
        print("="*60)
        print(f"\n密钥 (Base64): {real_key}\n")

        # 转换为Hex
        try:
            key_bytes = base64.b64decode(real_key)
            print(f"密钥 (Hex): {key_bytes.hex()}\n")
        except:
            pass

        print(f"💡 你可以使用这个密钥下载完整视频")
        print(f"   例如使用 N_m3u8DL-CLI 或其他下载工具\n")
    else:
        print("\n" + "="*60)
        print("❌ 未能找到真实密钥")
        print("="*60 + "\n")


def run_server(port=8888):
    """运行HTTP服务器"""
    server = HTTPServer(('0.0.0.0', port), KeyCaptureHandler)

    print("╔══════════════════════════════════════════════════════════════╗")
    print("║         HLS 密钥捕获助手 - 服务器模式                        ║")
    print("╚══════════════════════════════════════════════════════════════╝\n")

    print(f"🚀 服务器启动成功！")
    print(f"📡 监听地址: http://localhost:{port}")
    print(f"\n💡 请在浏览器中访问: http://localhost:{port}")
    print(f"   查看详细使用说明\n")
    print("="*60)
    print("等待浏览器连接...")
    print("="*60 + "\n")

    # 启动数据处理线程
    def data_processor():
        processed_count = 0
        while True:
            time.sleep(1)
            # 检查是否有新数据
            if len(KeyCaptureHandler.captured_data) > processed_count:
                for data in KeyCaptureHandler.captured_data[processed_count:]:
                    process_captured_data(data)
                    processed_count += 1

    processor_thread = threading.Thread(target=data_processor, daemon=True)
    processor_thread.start()

    # 启动服务器
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n🛑 服务器已停止\n")
        server.shutdown()


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='HLS 密钥捕获助手 - 配合浏览器使用',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('--port', '-p', type=int, default=8888,
                        help='服务器端口 (默认: 8888)')

    args = parser.parse_args()

    run_server(port=args.port)


if __name__ == "__main__":
    main()
