/**
 * CLI彩色报告模块
 * 使用chalk实现彩色终端输出格式，格式化科室违规报告、规则列表、统计摘要
 */

const chalk = require('chalk');

// 风险等级配色
const RISK_COLORS = {
    HIGH: chalk.red,
    MEDIUM: chalk.yellow,
    LOW: chalk.green
};

// 状态emoji
const EMOJI = {
    WARNING: '⚠️',
    ERROR: '❌',
    SUCCESS: '✅',
    STATS: '📊',
    DEPT: '📋',
    RULE: '📌',
    ARROW: '→'
};

/**
 * 格式化标题
 * @param {string} text - 标题文本
 * @returns {string} - 格式化后的标题
 */
function formatHeader(text) {
    const width = 60;
    const padding = Math.max(0, Math.floor((width - text.length) / 2));
    const lines = '═'.repeat(width);

    return [
        chalk.cyan(lines),
        chalk.cyan('═'.repeat(padding)) + chalk.white.bold(text) + chalk.cyan('═'.repeat(width - padding - text.length)),
        chalk.cyan(lines),
        ''
    ].join('\n');
}

/**
 * 格式化科室报告
 * @param {Object} deptStats - 科室统计数据
 * @param {Object} summary - 汇总统计
 * @returns {string} - 格式化的报告文本
 */
function formatDeptReport(deptStats, summary) {
    const lines = [];

    // 标题
    lines.push(formatHeader('科室级「语法错误」报告'));

    // 汇总信息
    lines.push(chalk.white('【汇总统计】'));
    lines.push(`  ${chalk.gray('科室总数:')} ${chalk.white(summary.total_depts)}`);
    lines.push(`  ${chalk.gray('记录总数:')} ${chalk.white(summary.total_records)}`);
    lines.push(`  ${chalk.gray('违规记录数:')} ${chalk.red(summary.total_violations)}`);
    lines.push(`  ${chalk.gray('总拒付金额:')} ${chalk.red('¥' + summary.total_rejection_amount.toLocaleString('zh-CN', { minimumFractionDigits: 2 }))}`);
    lines.push(`  ${chalk.gray('整体违规率:')} ${chalk.red((summary.overall_violation_rate * 100).toFixed(1) + '%')}`);
    lines.push('');

    // 科室排名表格
    lines.push(chalk.white('【科室排名】（按违规数降序）'));
    lines.push(chalk.cyan('┌' + '─'.repeat(60) + '┐'));
    lines.push(chalk.cyan('│') + chalk.white(` ${'科室代码'.padEnd(10)} ${'违规数'.padStart(8)} ${'违规率'.padStart(8)} ${'拒付金额'.padStart(12)} ${'风险等级'.padStart(10)} `) + chalk.cyan('│'));
    lines.push(chalk.cyan('├' + '─'.repeat(60) + '┤'));

    // 排序科室
    const sortedDepts = Object.entries(deptStats)
        .sort((a, b) => b[1].violation_records - a[1].violation_records);

    for (const [deptCode, stats] of sortedDepts) {
        const violationCount = stats.violation_records || 0;
        const violationRate = stats.violation_rate || 0;
        const rejectionAmount = stats.rejection_amount || 0;
        const highRisk = stats.high_risk_count || 0;
        const mediumRisk = stats.medium_risk_count || 0;

        // 计算风险等级
        let riskLevel, riskColor;
        if (highRisk > 3) {
            riskLevel = '🔴高危';
            riskColor = chalk.red;
        } else if (mediumRisk > 3 || violationRate > 0.2) {
            riskLevel = '🟡中危';
            riskColor = chalk.yellow;
        } else {
            riskLevel = '🟢低危';
            riskColor = chalk.green;
        }

        const row = ` │ ${deptCode.padEnd(10)} ${violationCount.toString().padStart(8)} ${(violationRate * 100).toFixed(1).padStart(7) + '%'} ¥${rejectionAmount.toLocaleString('zh-CN').padStart(11)} `;
        lines.push(chalk.cyan('│') + chalk.white(row) + riskColor(` ${riskLevel.padStart(10)} `) + chalk.cyan('│'));
    }

    lines.push(chalk.cyan('└' + '─'.repeat(60) + '┘'));
    lines.push('');

    // 高风险科室提示
    if (summary.high_risk_depts && summary.high_risk_depts.length > 0) {
        lines.push(chalk.red('【高风险科室预警】'));
        for (const dept of summary.high_risk_depts) {
            const stats = deptStats[dept];
            lines.push(`  ${chalk.red('⚠️')} ${chalk.white(dept)}: 违规${stats.violation_records}笔，拒付¥${stats.rejection_amount.toLocaleString('zh-CN')}`);
        }
        lines.push('');
    }

    return lines.join('\n');
}

/**
 * 格式化规则列表
 * @param {Array} rules - 规则列表
 * @param {number} limit - 显示条数限制
 * @returns {string} - 格式化的规则列表
 */
function formatRuleList(rules, limit = 20) {
    const lines = [];

    // 标题
    lines.push(formatHeader('拒付规则列表'));

    if (!rules || rules.length === 0) {
        lines.push(chalk.yellow('  暂无规则'));
        lines.push('');
        return lines.join('\n');
    }

    lines.push(chalk.cyan('┌' + '─'.repeat(70) + '┐'));
    lines.push(chalk.cyan('│') + chalk.white(` ${'排名'.padStart(4)} │ ${'诊断编码'.padEnd(12)} │ ${'操作编码'.padEnd(12)} │ ${'支持度'.padEnd(8)} │ ${'拒付率'.padEnd(8)} │ ${'样本数'.padEnd(6)} │`) + chalk.cyan('│'));
    lines.push(chalk.cyan('├' + '─'.repeat(70) + '┤'));

    const displayRules = rules.slice(0, limit);

    displayRules.forEach((rule, index) => {
        const itemset = rule.itemset || [];
        const diagnosis = (itemset[0] || '-').toString();
        const operation = (itemset[1] || '-').toString();
        const support = (rule.support || 0).toFixed(4);
        const rejectionRate = rule.rejection_rate || 0;
        const totalCount = rule.total_count || 0;
        const riskLevel = rule.risk_level || 'UNKNOWN';

        // 风险等级配色
        let rateColor = chalk.green;
        if (riskLevel === 'HIGH') rateColor = chalk.red;
        else if (riskLevel === 'MEDIUM') rateColor = chalk.yellow;

        const rejectionRateStr = (rejectionRate * 100).toFixed(1) + '%';

        const row = ` │ ${(index + 1).toString().padStart(4)} │ ${diagnosis.padEnd(12)} │ ${operation.padEnd(12)} │ ${support.padEnd(8)} │ `;
        lines.push(chalk.cyan('│') + chalk.white(row) + rateColor(`${rejectionRateStr.padEnd(8)} │ `) + chalk.white(`${totalCount.toString().padEnd(6)} │`));
    });

    lines.push(chalk.cyan('└' + '─'.repeat(70) + '┘'));
    lines.push(chalk.gray(`\n  共 ${rules.length} 条规则，显示前 ${displayRules.length} 条`));
    lines.push('');

    return lines.join('\n');
}

/**
 * 格式化统计摘要
 * @param {Object} stats - 统计信息
 * @returns {string} - 格式化的统计摘要
 */
function formatSummary(stats) {
    const lines = [];

    lines.push(formatHeader('分析结果摘要'));

    lines.push(`  ${chalk.gray('记录总数:')} ${chalk.white(stats.total_records)}`);
    lines.push(`  ${chalk.gray('规则总数:')} ${chalk.green(stats.total_rules)}`);
    lines.push(`  ${chalk.gray('违规记录数:')} ${chalk.red(stats.violation_count)}`);
    lines.push(`  ${chalk.gray('违规率:')} ${chalk.red((stats.violation_rate * 100).toFixed(1) + '%')}`);
    lines.push(`  ${chalk.gray('总拒付金额:')} ${chalk.red('¥' + stats.total_rejection_amount.toLocaleString('zh-CN', { minimumFractionDigits: 2 }))}`);
    lines.push(`  ${chalk.gray('涉及科室数:')} ${chalk.white(stats.dept_count)}`);
    lines.push('');

    // 风险分布
    if (stats.risk_distribution) {
        lines.push(chalk.white('【风险分布】'));
        for (const [level, count] of Object.entries(stats.risk_distribution)) {
            const color = RISK_COLORS[level] || chalk.white;
            lines.push(`  ${color('●')} ${level}: ${count} 条`);
        }
        lines.push('');
    }

    return lines.join('\n');
}

/**
 * 根据风险等级获取颜色
 * @param {string} level - 风险等级
 * @returns {Function} - chalk颜色函数
 */
function colorBySeverity(level) {
    return RISK_COLORS[level] || chalk.white;
}

/**
 * 格式化单条规则详情
 * @param {Object} rule - 规则对象
 * @returns {string} - 格式化的规则详情
 */
function formatRuleDetail(rule) {
    const lines = [];
    const riskLevel = rule.risk_level || 'UNKNOWN';
    const riskColor = colorBySeverity(riskLevel);
    const riskEmoji = riskLevel === 'HIGH' ? '🔴' : riskLevel === 'MEDIUM' ? '🟡' : '🟢';

    lines.push(chalk.cyan('┌' + '─'.repeat(50) + '┐'));
    lines.push(chalk.cyan('│') + riskColor(`  ${riskEmoji} 规则详情`) + chalk.cyan(' '.repeat(40) + '│'));
    lines.push(chalk.cyan('├' + '─'.repeat(50) + '┤'));

    const itemset = rule.itemset || [];
    lines.push(chalk.cyan('│') + chalk.white(`  诊断编码: ${itemset[0] || '-'}`) + chalk.cyan(' '.repeat(30) + '│'));
    lines.push(chalk.cyan('│') + chalk.white(`  操作编码: ${itemset[1] || '-'}`) + chalk.cyan(' '.repeat(30) + '│'));
    lines.push(chalk.cyan('│') + chalk.white(`  支持度: ${(rule.support || 0).toFixed(4)}`) + chalk.cyan(' '.repeat(32) + '│'));
    lines.push(chalk.cyan('│') + riskColor(`  拒付率: ${((rule.rejection_rate || 0) * 100).toFixed(1)}%`) + chalk.cyan(' '.repeat(32) + '│'));
    lines.push(chalk.cyan('│') + chalk.white(`  样本数: ${rule.total_count || 0}`) + chalk.cyan(' '.repeat(33) + '│'));
    lines.push(chalk.cyan('│') + chalk.white(`  拒付数: ${rule.rejection_count || 0}`) + chalk.cyan(' '.repeat(33) + '│'));
    lines.push(chalk.cyan('└' + '─'.repeat(50) + '┘'));

    return lines.join('\n');
}

/**
 * 格式化进度条
 * @param {number} current - 当前进度
 * @param {number} total - 总数
 * @param {number} width - 进度条宽度
 * @returns {string} - 格式化的进度条
 */
function formatProgressBar(current, total, width = 30) {
    const percentage = total > 0 ? current / total : 0;
    const filled = Math.round(percentage * width);
    const empty = width - filled;

    const bar = '█'.repeat(filled) + '░'.repeat(empty);
    const percentStr = (percentage * 100).toFixed(1) + '%';

    return chalk.cyan('[') + chalk.green(bar) + chalk.cyan('] ') + chalk.white(percentStr);
}

module.exports = {
    formatHeader,
    formatDeptReport,
    formatRuleList,
    formatSummary,
    colorBySeverity,
    formatRuleDetail,
    formatProgressBar,
    RISK_COLORS,
    EMOJI
};