"""
科室级报告生成器
按科室聚合违规记录数和拒付金额，生成科室「语法错误报告」
"""

from typing import Dict, List, Any, Optional
from collections import defaultdict


class DeptReportGenerator:
    """科室级报告生成器"""

    def __init__(self):
        self.dept_stats: Dict[str, Dict[str, Any]] = {}

    def aggregate_by_dept(
        self,
        matched_records: List[Dict[str, Any]]
    ) -> Dict[str, Dict[str, Any]]:
        """
        按科室聚合违规记录

        Args:
            matched_records: 匹配的记录列表（来自规则引擎的explain_record结果）

        Returns:
            Dict: 科室统计数据
        """
        dept_data = defaultdict(lambda: {
            'total_records': 0,
            'violation_records': 0,
            'rejection_amount': 0.0,
            'total_fee': 0.0,
            'matched_rules': [],
            'high_risk_count': 0,
            'medium_risk_count': 0,
            'low_risk_count': 0,
            'record_ids': []
        })

        for record in matched_records:
            dept = record.get('dept_code', 'UNKNOWN')
            if not dept:
                dept = 'UNKNOWN'

            dept_data[dept]['total_records'] += 1

            if record.get('has_violation', False):
                dept_data[dept]['violation_records'] += 1
                dept_data[dept]['record_ids'].append(record.get('record_id', ''))

                # 累计拒付金额
                rejection_amount = record.get('rejection_amount', 0.0)
                if isinstance(rejection_amount, (int, float)):
                    dept_data[dept]['rejection_amount'] += rejection_amount

                # 累计总费用
                total_fee = record.get('total_fee', 0.0)
                if isinstance(total_fee, (int, float)):
                    dept_data[dept]['total_fee'] += total_fee

                # 统计风险等级
                highest_risk = record.get('highest_risk', {})
                if highest_risk:
                    risk_level = highest_risk.get('risk_level', 'UNKNOWN')
                    if risk_level == 'HIGH':
                        dept_data[dept]['high_risk_count'] += 1
                    elif risk_level == 'MEDIUM':
                        dept_data[dept]['medium_risk_count'] += 1
                    elif risk_level == 'LOW':
                        dept_data[dept]['low_risk_count'] += 1

                # 收集匹配规则
                explanations = record.get('explanations', [])
                dept_data[dept]['matched_rules'].extend(explanations)

        self.dept_stats = dict(dept_data)
        return self.dept_stats

    def calculate_dept_stats(self, dept_data: Dict[str, Dict[str, Any]] = None) -> Dict[str, Dict[str, Any]]:
        """
        计算科室统计指标

        Args:
            dept_data: 科室数据（如果为 None，使用内部数据）

        Returns:
            Dict: 包含计算后指标的科室数据
        """
        target_data = dept_data if dept_data is not None else self.dept_stats

        for dept, stats in target_data.items():
            # 计算违规率
            total = stats.get('total_records', 0)
            violations = stats.get('violation_records', 0)
            stats['violation_rate'] = violations / total if total > 0 else 0.0

            # 计算平均拒付金额
            violation_count = stats.get('violation_records', 0)
            rejection_amount = stats.get('rejection_amount', 0.0)
            stats['avg_rejection'] = rejection_amount / violation_count if violation_count > 0 else 0.0

            # 计算预估扣款率（拒付金额/总费用）
            total_fee = stats.get('total_fee', 0.0)
            stats['rejection_rate'] = rejection_amount / total_fee if total_fee > 0 else 0.0

        return target_data

    def generate_summary(self, dept_stats: Dict[str, Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        生成汇总统计

        Args:
            dept_stats: 科室统计数据（如果为 None，使用内部数据）

        Returns:
            Dict: 汇总统计信息
        """
        target_stats = dept_stats if dept_stats is not None else self.dept_stats

        if not target_stats:
            return {
                'total_depts': 0,
                'total_records': 0,
                'total_violations': 0,
                'total_rejection_amount': 0.0,
                'overall_violation_rate': 0.0,
                'top_violation_dept': None,
                'high_risk_depts': []
            }

        total_records = sum(s.get('total_records', 0) for s in target_stats.values())
        total_violations = sum(s.get('violation_records', 0) for s in target_stats.values())
        total_rejection = sum(s.get('rejection_amount', 0.0) for s in target_stats.values())

        # 找出违规数最多的科室
        sorted_depts = sorted(
            target_stats.items(),
            key=lambda x: x[1].get('violation_records', 0),
            reverse=True
        )
        top_dept = sorted_depts[0] if sorted_depts else (None, {})

        # 高风险科室（违规率>30%或高风险数>5）
        high_risk_depts = [
            dept for dept, stats in target_stats.items()
            if stats.get('violation_rate', 0) > 0.3 or stats.get('high_risk_count', 0) > 5
        ]

        return {
            'total_depts': len(target_stats),
            'total_records': total_records,
            'total_violations': total_violations,
            'total_rejection_amount': total_rejection,
            'overall_violation_rate': total_violations / total_records if total_records > 0 else 0.0,
            'top_violation_dept': {
                'dept_code': top_dept[0],
                'violation_count': top_dept[1].get('violation_records', 0),
                'rejection_amount': top_dept[1].get('rejection_amount', 0.0)
            },
            'high_risk_depts': high_risk_depts
        }

    def format_dept_report(
        self,
        dept_stats: Dict[str, Dict[str, Any]] = None,
        include_details: bool = False
    ) -> str:
        """
        格式化科室报告为可读字符串

        Args:
            dept_stats: 科室统计数据（如果为 None，使用内部数据）
            include_details: 是否包含详细规则列表

        Returns:
            str: 格式化的报告文本
        """
        target_stats = dept_stats if dept_stats is not None else self.dept_stats

        if not target_stats:
            return "暂无科室数据"

        # 计算汇总
        summary = self.generate_summary(target_stats)

        # 按违规数排序
        sorted_depts = sorted(
            target_stats.items(),
            key=lambda x: x[1].get('violation_records', 0),
            reverse=True
        )

        lines = []
        lines.append("=" * 60)
        lines.append("科室级「语法错误」报告")
        lines.append("=" * 60)
        lines.append("")

        # 汇总信息
        lines.append("【汇总统计】")
        lines.append(f"  科室总数: {summary['total_depts']}")
        lines.append(f"  记录总数: {summary['total_records']}")
        lines.append(f"  违规记录数: {summary['total_violations']}")
        lines.append(f"  总拒付金额: ¥{summary['total_rejection_amount']:,.2f}")
        lines.append(f"  整体违规率: {summary['overall_violation_rate']:.1%}")
        lines.append("")

        # 科室排名
        lines.append("【科室排名】（按违规数降序）")
        lines.append("-" * 60)
        lines.append(f"{'科室代码':<12} {'违规数':>8} {'违规率':>8} {'拒付金额':>12} {'风险等级':>10}")
        lines.append("-" * 60)

        for dept_code, stats in sorted_depts:
            violation_count = stats.get('violation_records', 0)
            violation_rate = stats.get('violation_rate', 0.0)
            rejection_amount = stats.get('rejection_amount', 0.0)
            high_risk = stats.get('high_risk_count', 0)
            medium_risk = stats.get('medium_risk_count', 0)
            low_risk = stats.get('low_risk_count', 0)

            # 计算风险等级
            if high_risk > 3:
                risk_level = "🔴高危"
            elif medium_risk > 3:
                risk_level = "🟡中危"
            elif violation_rate > 0.2:
                risk_level = "🟡中危"
            else:
                risk_level = "🟢低危"

            lines.append(
                f"{dept_code:<12} {violation_count:>8} {violation_rate:>8.1%} "
                f"¥{rejection_amount:>11,.2f} {risk_level:>10}"
            )

        lines.append("-" * 60)
        lines.append("")

        # 高风险科室提示
        if summary['high_risk_depts']:
            lines.append("【高风险科室预警】")
            for dept in summary['high_risk_depts']:
                stats = target_stats[dept]
                lines.append(
                    f"  ⚠️ {dept}: 违规{stats.get('violation_records', 0)}笔，"
                    f"拒付¥{stats.get('rejection_amount', 0):,.2f}"
                )
            lines.append("")

        # 详细规则列表（可选）
        if include_details:
            lines.append("【违规规则详情】")
            for dept_code, stats in sorted_depts[:5]:  # 只显示前5
                if stats.get('matched_rules'):
                    lines.append(f"\n  {dept_code}:")
                    for rule in stats['matched_rules'][:3]:  # 最多显示3条
                        lines.append(f"    {rule}")

        lines.append("")
        lines.append("=" * 60)

        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典格式"""
        summary = self.generate_summary()
        return {
            'summary': summary,
            'dept_stats': self.dept_stats
        }


if __name__ == "__main__":
    # 测试科室报告生成器
    print("=== 科室级报告生成器测试 ===\n")

    # 创建模拟匹配记录
    matched_records = [
        {
            'record_id': 'R001',
            'dept_code': 'CARD',
            'total_fee': 5000.0,
            'rejection_amount': 2000.0,
            'has_violation': True,
            'highest_risk': {'risk_level': 'HIGH', 'rejection_rate': 0.7},
            'explanations': ['🔴 诊断I10 + 操作36.1\n   拒付率: 70.0% (7/10笔)\n   风险等级: HIGH']
        },
        {
            'record_id': 'R002',
            'dept_code': 'CARD',
            'total_fee': 3000.0,
            'rejection_amount': 1500.0,
            'has_violation': True,
            'highest_risk': {'risk_level': 'MEDIUM', 'rejection_rate': 0.5},
            'explanations': ['🟡 诊断I25 + 操作36.0\n   拒付率: 50.0% (5/10笔)\n   风险等级: MEDIUM']
        },
        {
            'record_id': 'R003',
            'dept_code': 'PULM',
            'total_fee': 4000.0,
            'rejection_amount': 0,
            'has_violation': False,
            'highest_risk': None,
            'explanations': []
        },
        {
            'record_id': 'R004',
            'dept_code': 'PULM',
            'total_fee': 6000.0,
            'rejection_amount': 3000.0,
            'has_violation': True,
            'highest_risk': {'risk_level': 'HIGH', 'rejection_rate': 0.8},
            'explanations': ['🔴 诊断J18 + 操作96.05\n   拒付率: 80.0% (8/10笔)\n   风险等级: HIGH']
        },
        {
            'record_id': 'R005',
            'dept_code': 'GI',
            'total_fee': 2000.0,
            'rejection_amount': 800.0,
            'has_violation': True,
            'highest_risk': {'risk_level': 'LOW', 'rejection_rate': 0.3},
            'explanations': ['🟢 诊断K29 + 操作44.13\n   拒付率: 30.0% (3/10笔)\n   风险等级: LOW']
        },
        {
            'record_id': 'R006',
            'dept_code': 'CARD',
            'total_fee': 4500.0,
            'rejection_amount': 0,
            'has_violation': False,
            'highest_risk': None,
            'explanations': []
        },
    ]

    # 生成报告
    generator = DeptReportGenerator()
    dept_stats = generator.aggregate_by_dept(matched_records)
    generator.calculate_dept_stats()

    # 输出报告
    report = generator.format_dept_report(include_details=True)
    print(report)

    # 导出字典
    result = generator.to_dict()
    print("\n=== 汇总统计 ===")
    print(f"总科室数: {result['summary']['total_depts']}")
    print(f"总违规数: {result['summary']['total_violations']}")
    print(f"高风险科室: {result['summary']['high_risk_depts']}")

    print("\n测试完成!")