#!/usr/bin/env node

/**
 * insurance-grammar-detector CLI
 * 医保结算「语法」检测器 - Node.js CLI入口
 */

const { Command } = require('commander');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

// 配色方案
const chalk = require('chalk');

// 获取项目根目录
const projectRoot = path.resolve(__dirname, '..');

/**
 * 调用Python模块
 * @param {string} module - 模块名（不含.py后缀）
 * @param {string[]} args - 命令行参数
 * @returns {Promise<string>} - 命令输出
 */
function callPython(module, args = []) {
    return new Promise((resolve, reject) => {
        const pythonExe = process.platform === 'win32' ? 'python' : 'python3';
        const scriptPath = path.join(projectRoot, 'src', `${module}.py`);

        if (!fs.existsSync(scriptPath)) {
            reject(new Error(`脚本不存在: ${scriptPath}`));
            return;
        }

        const child = spawn(pythonExe, [scriptPath, ...args], {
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
            if (code === 0) {
                resolve(stdout);
            } else {
                reject(new Error(stderr || `命令失败，退出码: ${code}`));
            }
        });

        child.on('error', (err) => {
            reject(err);
        });
    });
}

/**
 * 显示进度指示器（简单的文字动画）
 */
class Spinner {
    constructor(message) {
        this.message = message;
        this.frames = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏'];
        this.current = 0;
        this.interval = null;
    }

    start() {
        process.stdout.write(chalk.cyan(`${this.frames[0]} ${this.message}`));
        this.interval = setInterval(() => {
            this.current = (this.current + 1) % this.frames.length;
            process.stdout.write(`\r${chalk.cyan(this.frames[this.current])} ${this.message}`);
        }, 100);
    }

    stop(text) {
        if (this.interval) {
            clearInterval(this.interval);
            this.interval = null;
        }
        process.stdout.write(`\r${chalk.green('✓')} ${text}\n`);
    }

    error(text) {
        if (this.interval) {
            clearInterval(this.interval);
            this.interval = null;
        }
        process.stdout.write(`\r${chalk.red('✗')} ${text}\n`);
    }
}

// 创建CLI应用
const program = new Command();

program
    .name('ig-detector')
    .description('医保结算「语法」检测器 - 挖掘和检测高拒付率的诊断+操作组合')
    .version('1.0.0');

// analyze 命令
program
    .command('analyze')
    .description('分析结算数据，挖掘规则并检测违规')
    .option('-i, --input <path>', '输入数据文件（CSV或JSON）', 'data/insurance_records.csv')
    .option('-r, --rules <path>', '规则文件路径（可选）')
    .option('-o, --output <path>', '报告输出路径（可选）')
    .option('-s, --min-support <float>', '最小支持度', '0.03')
    .option('-t, --min-rejection <float>', '最小拒付率', '0.3')
    .option('--details', '包含详细规则列表')
    .option('--format <type>', '输出格式（text/html）', 'text')
    .action(async (options) => {
        console.log(chalk.blue.bold('\n=== 医保结算「语法」检测器 ===\n'));

        const spinner = new Spinner('正在分析数据...');
        spinner.start();

        try {
            const args = [
                'main.py', 'analyze',
                '--input', options.input,
                '--min-support', options.minSupport,
                '--min-rejection', options.minRejection
            ];

            if (options.rules) {
                args.push('--rules', options.rules);
            }

            if (options.output) {
                args.push('--output', options.output);
            }

            if (options.details) {
                args.push('--details');
            }

            const output = await callPython('main', args.slice(1));
            spinner.stop('分析完成');

            console.log(chalk.white(output));

        } catch (error) {
            spinner.error('分析失败');
            console.error(chalk.red(`错误: ${error.message}`));
            process.exit(1);
        }
    });

// generate-data 命令
program
    .command('generate-data')
    .description('生成模拟医保结算数据')
    .option('-c, --count <number>', '生成记录数量', '5000')
    .option('-o, --output <path>', '输出文件路径', 'data/insurance_records.csv')
    .action(async (options) => {
        console.log(chalk.blue.bold('\n=== 生成模拟数据 ===\n'));

        const spinner = new Spinner(`正在生成 ${options.count} 条记录...`);
        spinner.start();

        try {
            const args = [
                '--output', options.output,
                '--count', options.count
            ];

            const output = await callPython('data_simulator', args);
            spinner.stop('数据生成完成');

            console.log(chalk.white(output));

        } catch (error) {
            spinner.error('数据生成失败');
            console.error(chalk.red(`错误: ${error.message}`));
            process.exit(1);
        }
    });

// list-rules 命令
program
    .command('list-rules')
    .description('列出已挖掘的拒付规则')
    .option('-r, --rules <path>', '规则文件路径', 'data/rules.json')
    .option('-f, --format <type>', '输出格式（json/table）', 'table')
    .option('-l, --limit <number>', '显示条数限制', '20')
    .action(async (options) => {
        console.log(chalk.blue.bold('\n=== 拒付规则列表 ===\n'));

        try {
            // 读取规则文件
            if (!fs.existsSync(options.rules)) {
                console.error(chalk.red(`规则文件不存在: ${options.rules}`));
                console.log(chalk.yellow('提示: 请先运行 analyze 命令挖掘规则'));
                process.exit(1);
            }

            const rulesData = JSON.parse(fs.readFileSync(options.rules, 'utf-8'));
            const rules = rulesData.rules || [];

            if (rules.length === 0) {
                console.log(chalk.yellow('暂无规则'));
                return;
            }

            // 限制显示条数
            const displayRules = rules.slice(0, parseInt(options.limit));

            if (options.format === 'json') {
                console.log(JSON.stringify(displayRules, null, 2));
            } else {
                // 表格格式
                console.log(chalk.white('┌' + '─'.repeat(70) + '┐'));
                console.log(chalk.white(`│ ${'排名'.padStart(4)} │ ${'诊断编码'.padEnd(10)} │ ${'操作编码'.padEnd(10)} │ ${'支持度'.padEnd(8)} │ ${'拒付率'.padEnd(8)} │ ${'样本数'.padEnd(6)} │`));
                console.log(chalk.white('├' + '─'.repeat(70) + '┤'));

                displayRules.forEach((rule, index) => {
                    const itemset = rule.itemset || [];
                    const diagnosis = itemset[0] || '-';
                    const operation = itemset[1] || '-';
                    const support = (rule.support || 0).toFixed(4);
                    const rejectionRate = ((rule.rejection_rate || 0) * 100).toFixed(1) + '%';
                    const totalCount = rule.total_count || 0;

                    // 风险等级配色
                    let rateColor = chalk.green;
                    if (rule.risk_level === 'HIGH') rateColor = chalk.red;
                    else if (rule.risk_level === 'MEDIUM') rateColor = chalk.yellow;

                    console.log(chalk.white(`│ ${(index + 1).toString().padStart(4)} │ ${diagnosis.toString().padEnd(10)} │ ${operation.toString().padEnd(10)} │ ${support.padEnd(8)} │ `) + rateColor(`${rejectionRate.padEnd(8)} │ `) + chalk.white(`${totalCount.toString().padEnd(6)} │`));
                });

                console.log(chalk.white('└' + '─'.repeat(70) + '┘'));
                console.log(chalk.gray(`\n共 ${rules.length} 条规则，显示前 ${displayRules.length} 条`));
            }

        } catch (error) {
            console.error(chalk.red(`错误: ${error.message}`));
            process.exit(1);
        }
    });

// export-rules 命令
program
    .command('export-rules')
    .description('导出规则为Excel或CSV格式')
    .option('-r, --rules <path>', '规则文件路径', 'data/rules.json')
    .option('-o, --output <path>', '输出文件路径')
    .option('-f, --format <type>', '输出格式（xlsx/csv）', 'csv')
    .action(async (options) => {
        console.log(chalk.blue.bold('\n=== 导出规则 ===\n'));

        const spinner = new Spinner('正在导出规则...');
        spinner.start();

        try {
            if (!fs.existsSync(options.rules)) {
                spinner.error('规则文件不存在');
                console.error(chalk.red(`文件不存在: ${options.rules}`));
                process.exit(1);
            }

            // 使用Python的导出功能
            const outputPath = options.output || options.rules.replace('.json', `.${options.format}`);

            const args = [
                'rule_exporter.py',
                '--input', options.rules,
                '--output', outputPath,
                '--format', options.format
            ];

            await callPython('rule_exporter', args);
            spinner.stop('规则导出完成');

            console.log(chalk.green(`规则已导出到: ${outputPath}`));

        } catch (error) {
            spinner.error('导出失败');
            console.error(chalk.red(`错误: ${error.message}`));
            process.exit(1);
        }
    });

// 帮助信息
program.on('--help', () => {
    console.log(chalk.blue.bold('\n=== 使用示例 ==='));
    console.log(chalk.white('  # 分析数据（自动挖掘规则）'));
    console.log(chalk.gray('  $ ig-detector analyze -i data/insurance_records.csv'));
    console.log(chalk.white('  # 使用已有规则分析'));
    console.log(chalk.gray('  $ ig-detector analyze -i data/insurance_records.csv -r data/rules.json'));
    console.log(chalk.white('  # 生成模拟数据'));
    console.log(chalk.gray('  $ ig-detector generate-data -c 5000'));
    console.log(chalk.white('  # 列出规则'));
    console.log(chalk.gray('  $ ig-detector list-rules -r data/rules.json'));
    console.log(chalk.white('  # 导出规则为CSV'));
    console.log(chalk.gray('  $ ig-detector export-rules -r data/rules.json -f csv'));
});

// 解析命令行参数
program.parse(process.argv);

// 如果没有子命令，显示帮助
if (!process.argv.slice(2).length) {
    program.help();
}