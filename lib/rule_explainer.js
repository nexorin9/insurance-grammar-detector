/**
 * CLI规则解释模块
 * 为每条拒付规则生成人类可读的解释
 */

// 诊断编码到中文名称的映射
const DIAGNOSIS_NAMES = {
    'J18.900': '肺炎',
    'J44.151': '慢性阻塞性肺疾病急性加重',
    'J45.903': '支气管哮喘',
    'J20.900': '急性支气管炎',
    'J02.900': '急性咽炎',
    'I10.x00': '高血压',
    'I25.103': '冠状动脉粥样硬化性心脏病',
    'I50.900': '心力衰竭',
    'I48.901': '心房颤动',
    'I63.900': '脑梗死',
    'K29.500': '慢性胃炎',
    'K74.602': '肝硬化',
    'K80.200': '胆囊结石',
    'K35.900': '急性阑尾炎',
    'K56.700': '肠梗阻',
    'E11.900': '2型糖尿病',
    'E03.900': '甲状腺功能减退症',
    'E05.900': '甲状腺功能亢进症',
    'N18.900': '慢性肾功能不全',
    'N39.000': '泌尿系统感染',
    'M54.500': '腰背痛',
    'M79.300': '滑膜炎',
    'G40.900': '癫痫',
    'G45.900': '短暂性脑缺血发作',
    'D69.600': '血小板减少症',
    'S72.000': '股骨颈骨折',
    'T84.400': '骨折术后愈合不良'
};

// 操作编码到中文名称的映射
const OPERATION_NAMES = {
    '33.410': '支气管镜检查',
    '96.050': '气管插管',
    '31.100': '气管切开术',
    '36.050': '冠状动脉造影',
    '36.120': '冠脉支架植入',
    '37.220': '心脏超声检查',
    '89.510': '心电图',
    '88.550': '冠脉CT',
    '44.130': '胃镜检查',
    '45.230': '结肠镜检查',
    '51.230': '腹腔镜胆囊切除术',
    '47.010': '阑尾切除术（开腹）',
    '54.210': '腹腔镜手术',
    '06.890': '甲状腺部分切除术',
    '55.030': '经皮肾穿刺',
    '56.330': '输尿管镜检查',
    '79.350': '骨折内固定术',
    '81.540': '膝关节置换术',
    '85.120': '乳房肿块切除术',
    '01.240': '开颅血肿清除术',
    '89.700': '全身体检',
    '87.410': '腹部CT',
    '88.010': '头颅CT',
    '99.710': '输液治疗',
    '99.600': '输血'
};

// 风险等级emoji
const RISK_EMOJI = {
    'HIGH': '🔴',
    'MEDIUM': '🟡',
    'LOW': '🟢'
};

// 风险等级描述
const RISK_DESCRIPTIONS = {
    'HIGH': '高风险 - 需重点关注',
    'MEDIUM': '中风险 - 建议核查',
    'LOW': '低风险 - 常规监控'
};

/**
 * 规则解释器类
 */
class RuleExplainer {
    constructor() {
        this.diagnosis_names = DIAGNOSIS_NAMES;
        this.operation_names = OPERATION_NAMES;
    }

    /**
     * 获取诊断编码的中文名称
     * @param {string|number} code - 诊断编码
     * @returns {string} - 中文名称或原始编码
     */
    get_diagnosis_name(code) {
        const key = code.toString();
        return this.diagnosis_names[key] || `诊断编码${key}`;
    }

    /**
     * 获取操作编码的中文名称
     * @param {string|number} code - 操作编码
     * @returns {string} - 中文名称或原始编码
     */
    get_operation_name(code) {
        const key = code.toString();
        return this.operation_names[key] || `操作编码${key}`;
    }

    /**
     * 解释单条规则
     * @param {Object} rule - 规则对象
     * @returns {string} - 人类可读的解释文本
     */
    explain_rule(rule) {
        const itemset = rule.itemset || [];
        const diagnosis = itemset[0] || null;
        const operation = itemset[1] || null;

        const diag_name = diagnosis ? this.get_diagnosis_name(diagnosis) : '未知诊断';
        const op_name = operation ? this.get_operation_name(operation) : '未知操作';

        const support = (rule.support || 0).toFixed(4);
        const rejection_rate = rule.rejection_rate || 0;
        const total_count = rule.total_count || 0;
        const rejection_count = rule.rejection_count || 0;
        const risk_level = rule.risk_level || 'UNKNOWN';

        const risk_emoji = RISK_EMOJI[risk_level] || '⚪';
        const risk_desc = RISK_DESCRIPTIONS[risk_level] || '未知风险';

        const lines = [
            `${risk_emoji} ${diag_name} + ${op_name}`,
            `   拒付率: ${(rejection_rate * 100).toFixed(1)}% (${rejection_count}/${total_count}笔)`,
            `   支持度: ${support}`,
            `   风险等级: ${risk_desc}`
        ];

        return lines.join('\n');
    }

    /**
     * 生成规则的中文描述
     * @param {Object} rule - 规则对象
     * @returns {string} - 简洁的中文描述
     */
    generate_description(rule) {
        const itemset = rule.itemset || [];
        const diagnosis = itemset[0] || null;
        const operation = itemset[1] || null;

        const diag_name = diagnosis ? this.get_diagnosis_name(diagnosis) : '未知';
        const op_name = operation ? this.get_operation_name(operation) : '未知';

        const rejection_rate = (rule.rejection_rate || 0) * 100;
        const risk_level = rule.risk_level || 'UNKNOWN';

        const risk_desc = risk_level === 'HIGH' ? '高' : risk_level === 'MEDIUM' ? '中' : '低';

        return `${diag_name} + ${op_name} 组合，拒付率${rejection_rate.toFixed(1)}%，风险${risk_desc}`;
    }

    /**
     * 生成改进建议
     * @param {Object} rule - 规则对象
     * @returns {string} - 改进建议文本
     */
    generate_recommendation(rule) {
        const itemset = rule.itemset || [];
        const diagnosis = itemset[0] || null;
        const operation = itemset[1] || null;

        const diag_name = diagnosis ? this.get_diagnosis_name(diagnosis) : '该诊断';
        const op_name = operation ? this.get_operation_name(operation) : '该操作';

        const rejection_rate = rule.rejection_rate || 0;
        const risk_level = rule.risk_level || 'UNKNOWN';

        let recommendations = [];

        if (risk_level === 'HIGH') {
            recommendations.push(`建议对该组合（${diag_name}+${op_name}）进行专项审查`);
            recommendations.push('检查是否存在过度医疗或套餐式检查');
            recommendations.push('考虑与临床科室沟通确认诊疗合理性');
        } else if (risk_level === 'MEDIUM') {
            recommendations.push(`建议关注该组合（${diag_name}+${op_name}）的结算规范`);
            recommendations.push('核对操作与诊断的关联性');
        } else {
            recommendations.push(`该组合（${diag_name}+${op_name}）风险较低，常规监控即可`);
        }

        if (rejection_rate > 0.5) {
            recommendations.push('注意：该组合拒付率超过50%，需重点关注');
        }

        return recommendations.join('\n');
    }

    /**
     * 批量解释规则
     * @param {Array} rules - 规则列表
     * @returns {Array} - 解释文本列表
     */
    explain_rules(rules) {
        return rules.map(rule => this.explain_rule(rule));
    }

    /**
     * 获取规则摘要
     * @param {Array} rules - 规则列表
     * @returns {Object} - 规则摘要统计
     */
    get_rules_summary(rules) {
        if (!rules || rules.length === 0) {
            return {
                total: 0,
                high_risk: 0,
                medium_risk: 0,
                low_risk: 0,
                avg_rejection_rate: 0
            };
        }

        const high_risk = rules.filter(r => r.risk_level === 'HIGH').length;
        const medium_risk = rules.filter(r => r.risk_level === 'MEDIUM').length;
        const low_risk = rules.filter(r => r.risk_level === 'LOW').length;

        const total_rejection_rate = rules.reduce((sum, r) => sum + (r.rejection_rate || 0), 0);

        return {
            total: rules.length,
            high_risk,
            medium_risk,
            low_risk,
            avg_rejection_rate: total_rejection_rate / rules.length
        };
    }
}

module.exports = RuleExplainer;