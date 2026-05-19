/**
 * 功能测试：CLI analyze命令
 * 测试 CLI analyze 命令的输入输出
 */

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

// 项目根目录
const projectRoot = path.resolve(__dirname, '..');

/**
 * 执行CLI命令
 * @param {string[]} args - 命令行参数
 * @returns {Promise<{stdout: string, stderr: string, code: number}>}
 */
function runCLI(args) {
    return new Promise((resolve, reject) => {
        const child = spawn('node', ['./bin/cli.js', ...args], {
            cwd: projectRoot,
            stdio: ['pipe', 'pipe', 'pipe']
        });

        let stdout = '';
        let stderr = '';

        child.stdout.on('data', (data) => {
            stdout += data.toString();
        });

        child.stderr.on('data', (data) => {
            stderr += data.toString();
        });

        child.on('close', (code) => {
            resolve({ stdout, stderr, code });
        });

        child.on('error', reject);
    });
}

/**
 * 测试analyze命令 - 文件不存在错误处理
 */
async function testAnalyzeFileNotFound() {
    console.log('Testing analyze with non-existent file...');

    const result = await runCLI(['analyze', '-i', 'non_existent_file.csv']);

    if (result.code !== 0) {
        console.log('✓ Error handling works correctly');
        return true;
    }

    console.log('✗ Expected error for non-existent file');
    return false;
}

/**
 * 测试analyze命令 - 帮助信息
 */
async function testAnalyzeHelp() {
    console.log('Testing analyze --help...');

    const result = await runCLI(['analyze', '--help']);

    if (result.stdout.includes('analyze')) {
        console.log('✓ Help information displayed');
        return true;
    }

    console.log('✗ Help information not displayed');
    return false;
}

/**
 * 主测试函数
 */
async function runTests() {
    console.log('=== CLI analyze 命令测试 ===\n');

    let passed = 0;
    let failed = 0;

    // 测试1：错误处理
    if (await testAnalyzeFileNotFound()) {
        passed++;
    } else {
        failed++;
    }

    // 测试2：帮助信息
    if (await testAnalyzeHelp()) {
        passed++;
    } else {
        failed++;
    }

    console.log(`\n=== 测试结果: ${passed} 通过, ${failed} 失败 ===`);

    process.exit(failed > 0 ? 1 : 0);
}

runTests().catch(err => {
    console.error('Test error:', err);
    process.exit(1);
});