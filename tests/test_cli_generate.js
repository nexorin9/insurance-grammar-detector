/**
 * 功能测试：CLI generate-data命令
 * 测试 CLI generate-data 命令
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
 * 测试generate-data命令
 */
async function testGenerateData() {
    console.log('Testing generate-data command...');

    const outputPath = path.join(projectRoot, 'data', 'test_output.csv');

    const result = await runCLI([
        'generate-data',
        '-c', '100',
        '-o', outputPath
    ]);

    // 检查输出文件是否存在
    if (fs.existsSync(outputPath)) {
        console.log('✓ Output file created');

        // 检查文件内容
        const content = fs.readFileSync(outputPath, 'utf-8');
        const lines = content.split('\n').filter(line => line.trim());

        if (lines.length > 1) {
            console.log(`✓ File contains ${lines.length - 1} data rows`);
            fs.unlinkSync(outputPath);
            return true;
        }
    }

    console.log('✗ Output file not created or empty');
    return false;
}

/**
 * 主测试函数
 */
async function runTests() {
    console.log('=== CLI generate-data 命令测试 ===\n');

    let passed = 0;
    let failed = 0;

    if (await testGenerateData()) {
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