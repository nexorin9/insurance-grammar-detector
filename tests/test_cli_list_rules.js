/**
 * 功能测试：CLI list-rules命令
 * 测试 CLI list-rules 命令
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
 * 测试list-rules命令 - 无规则文件
 */
async function testListRulesNoFile() {
    console.log('Testing list-rules with no rules file...');

    const result = await runCLI(['list-rules', '-r', 'non_existent_rules.json']);

    // 应该报错，因为文件不存在
    if (result.code !== 0 || result.stdout.includes('不存在')) {
        console.log('✓ Error handling works correctly');
        return true;
    }

    console.log('✗ Expected error for non-existent rules file');
    return false;
}

/**
 * 测试list-rules命令 - 帮助信息
 */
async function testListRulesHelp() {
    console.log('Testing list-rules --help...');

    const result = await runCLI(['list-rules', '--help']);

    if (result.stdout.includes('list-rules')) {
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
    console.log('=== CLI list-rules 命令测试 ===\n');

    let passed = 0;
    let failed = 0;

    // 测试1：错误处理
    if (await testListRulesNoFile()) {
        passed++;
    } else {
        failed++;
    }

    // 测试2：帮助信息
    if (await testListRulesHelp()) {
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