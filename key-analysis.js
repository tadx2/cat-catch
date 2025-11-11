/**
 * 密钥分析脚本
 * 分析M3U8声明的密钥和真实密钥的关系
 */

// M3U8中声明的密钥
const declaredKeyHex = 'd0bb96929691968c979a9bd2bc97908d';
const declaredKeyBase64 = '0LuWkpaRloyXmpvSvJeQjQ==';

// 真实的密钥
const realKeyBase64 = 'Vz/HJcK13lQ2H9YsE67PfA==';

// 辅助函数
function hexToBuffer(hex) {
    const buffer = new Uint8Array(16);
    for (let i = 0; i < 16; i++) {
        buffer[i] = parseInt(hex.substr(i * 2, 2), 16);
    }
    return buffer;
}

function base64ToBuffer(base64) {
    const decoded = Buffer.from(base64, 'base64');
    return new Uint8Array(decoded);
}

function bufferToHex(buffer) {
    return Array.from(buffer)
        .map(b => b.toString(16).padStart(2, '0'))
        .join('');
}

function bufferToBase64(buffer) {
    return Buffer.from(buffer).toString('base64');
}

// 转换分析
console.log('=== 密钥分析 ===\n');

console.log('1. M3U8声明的密钥:');
const declaredBuffer = hexToBuffer(declaredKeyHex);
console.log('   Hex:    ', declaredKeyHex);
console.log('   Base64: ', bufferToBase64(declaredBuffer));
console.log('   Bytes:  ', Array.from(declaredBuffer).join(', '));
console.log('');

console.log('2. 真实密钥:');
const realBuffer = base64ToBuffer(realKeyBase64);
const realKeyHex = bufferToHex(realBuffer);
console.log('   Base64: ', realKeyBase64);
console.log('   Hex:    ', realKeyHex);
console.log('   Bytes:  ', Array.from(realBuffer).join(', '));
console.log('');

console.log('3. 关系分析:');
console.log('   是否相同: ', declaredKeyHex === realKeyHex ? '是' : '否');
console.log('');

// 尝试找出转换规律
console.log('4. 逐字节对比:');
console.log('   Index  | Declared | Real     | Diff  | XOR');
console.log('   -------|----------|----------|-------|-----');
for (let i = 0; i < 16; i++) {
    const d = declaredBuffer[i];
    const r = realBuffer[i];
    const diff = r - d;
    const xor = d ^ r;
    console.log(`   ${i.toString().padStart(2)}     | 0x${d.toString(16).padStart(2, '0')}     | 0x${r.toString(16).padStart(2, '0')}     | ${diff.toString().padStart(4)} | 0x${xor.toString(16).padStart(2, '0')}`);
}
console.log('');

// 检查是否是XOR关系
const xorPattern = [];
for (let i = 0; i < 16; i++) {
    xorPattern.push(declaredBuffer[i] ^ realBuffer[i]);
}
console.log('5. XOR模式:');
console.log('   XOR值: ', xorPattern.map(b => '0x' + b.toString(16).padStart(2, '0')).join(', '));
console.log('   是否有规律: ', xorPattern.every((v, i, arr) => v === arr[0]) ? `是（全部为 0x${xorPattern[0].toString(16).padStart(2, '0')}）` : '否（无明显规律）');
console.log('');

// 检查是否是移位关系
console.log('6. 移位/旋转检测:');
let found = false;
for (let shift = 0; shift < 16; shift++) {
    let match = true;
    for (let i = 0; i < 16; i++) {
        if (declaredBuffer[(i + shift) % 16] !== realBuffer[i]) {
            match = false;
            break;
        }
    }
    if (match) {
        console.log(`   ✅ 发现循环移位: 右移 ${shift} 字节`);
        found = true;
        break;
    }
}
if (!found) {
    console.log('   ❌ 不是简单的循环移位关系');
}
console.log('');

// 检查是否是倒序
console.log('7. 倒序检测:');
let reversed = true;
for (let i = 0; i < 16; i++) {
    if (declaredBuffer[i] !== realBuffer[15 - i]) {
        reversed = false;
        break;
    }
}
console.log('   是否倒序: ', reversed ? '是' : '否');
console.log('');

// 检查是否是字节交换（4字节块）
console.log('8. 字节序转换检测（4字节块）:');
let endianSwap = true;
for (let i = 0; i < 4; i++) {
    for (let j = 0; j < 4; j++) {
        const declaredIdx = i * 4 + j;
        const realIdx = i * 4 + (3 - j);
        if (declaredBuffer[declaredIdx] !== realBuffer[realIdx]) {
            endianSwap = false;
            break;
        }
    }
    if (!endianSwap) break;
}
console.log('   是否4字节大小端转换: ', endianSwap ? '是' : '否');
console.log('');

// 总结
console.log('=== 结论 ===');
console.log('这是两个完全不同的密钥，没有明显的数学转换关系。');
console.log('这意味着真实密钥是通过其他渠道获取的，而不是从M3U8声明的密钥转换而来。');
console.log('');
console.log('可能的情况:');
console.log('1. M3U8中的密钥是诱饵/混淆密钥');
console.log('2. 真实密钥通过JavaScript动态生成');
console.log('3. 真实密钥通过API请求获取');
console.log('4. 真实密钥嵌入在JSON配置或页面数据中');
console.log('');
console.log('建议的查找策略:');
console.log('1. 使用拦截脚本监控所有网络请求');
console.log('2. 监控Base64解码操作（真实密钥是Base64格式）');
console.log('3. 监控Uint8Array创建（16字节）');
console.log('4. 检查页面的全局变量和配置对象');
console.log('5. 分析视频播放器的JavaScript代码');
