"""
HTML报告生成器
基于模板生成HTML格式的科室违规报告
"""

from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime


class HtmlReportGenerator:
    """HTML报告生成器"""

    def __init__(self, template_path: str = None):
        if template_path is None:
            template_path = Path(__file__).parent.parent / 'templates' / 'report_template.html'

        self.template_path = Path(template_path)
        self.template_content = ""

        if self.template_path.exists():
            with open(self.template_path, 'r', encoding='utf-8') as f:
                self.template_content = f.read()

    def render_dept_table(self, dept_stats: Dict[str, Dict[str, Any]]) -> str:
        """渲染科室表格"""
        rows = []
        for dept_code, stats in sorted(dept_stats.items(), key=lambda x: x[1].get('violation_records', 0), reverse=True):
            violation_count = stats.get('violation_records', 0)
            violation_rate = stats.get('violation_rate', 0)
            rejection_amount = stats.get('rejection_amount', 0)
            high_risk = stats.get('high_risk_count', 0)
            medium_risk = stats.get('medium_risk_count', 0)

            # 风险等级
            if high_risk > 3:
                risk_class = 'risk-high'
                risk_text = '🔴高危'
            elif medium_risk > 3 or violation_rate > 0.2:
                risk_class = 'risk-medium'
                risk_text = '🟡中危'
            else:
                risk_class = 'risk-low'
                risk_text = '🟢低危'

            rows.append(f"""
                <tr>
                    <td>{dept_code}</td>
                    <td>{violation_count}</td>
                    <td>{(violation_rate * 100):.1f}%</td>
                    <td>¥{rejection_amount:,.2f}</td>
                    <td class="{risk_class}">{risk_text}</td>
                </tr>
            """)

        return "\n".join(rows)

    def render_rule_details(self, rules: List[Dict[str, Any]]) -> str:
        """渲染规则详情"""
        rows = []
        for rule in rules[:50]:  # 最多显示50条
            itemset = rule.get('itemset', [])
            diagnosis = itemset[0] if len(itemset) > 0 else '-'
            operation = itemset[1] if len(itemset) > 1 else '-'
            support = rule.get('support', 0)
            rejection_rate = rule.get('rejection_rate', 0)
            total_count = rule.get('total_count', 0)
            risk_level = rule.get('risk_level', 'UNKNOWN')

            risk_class = f"risk-{risk_level.lower()}" if risk_level != 'UNKNOWN' else 'risk-low'
            risk_text = '🔴高危' if risk_level == 'HIGH' else '🟡中危' if risk_level == 'MEDIUM' else '🟢低危'

            rows.append(f"""
                <tr>
                    <td>{diagnosis}</td>
                    <td>{operation}</td>
                    <td>{support:.4f}</td>
                    <td>{(rejection_rate * 100):.1f}%</td>
                    <td>{total_count}</td>
                    <td class="{risk_class}">{risk_text}</td>
                </tr>
            """)

        return "\n".join(rows)

    def render_charts(self, dept_stats: Dict[str, Dict[str, Any]]) -> str:
        """渲染图表数据（JavaScript代码）"""
        labels = []
        data = []

        for dept_code, stats in sorted(dept_stats.items(), key=lambda x: x[1].get('violation_records', 0), reverse=True):
            labels.append(f"'{dept_code}'")
            data.append(stats.get('violation_records', 0))

        return f"""
            labels: [{', '.join(labels)}],
            datasets: [{{
                label: '违规数',
                data: [{', '.join(map(str, data))}],
                backgroundColor: 'rgba(231, 76, 60, 0.8)'
            }}]
        """

    def save_report(self, html: str, output_path: str) -> None:
        """保存HTML报告"""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)

    def generate_report(
        self,
        dept_stats: Dict[str, Dict[str, Any]],
        rules: List[Dict[str, Any]],
        summary: Dict[str, Any],
        output_path: str = None
    ) -> str:
        """生成完整的HTML报告"""

        if not self.template_content:
            raise ValueError("Template not loaded")

        # 替换数据
        html = self.template_content

        # 替换汇总数据
        html = html.replace('id="total-records">-</div>', f'id="total-records">{summary.get("total_records", 0)}</div>')
        html = html.replace('id="violation-count">-</div>', f'id="violation-count">{summary.get("violation_count", 0)}</div>')
        html = html.replace('id="rejection-amount">-</div>', f'id="rejection-amount">¥{summary.get("total_rejection_amount", 0):,.2f}</div>')
        html = html.replace('id="violation-rate">-</div>', f'id="violation-rate">{(summary.get("overall_violation_rate", 0) * 100):.1f}%</div>')
        html = html.replace('id="generate-time">-</div>', f'id="generate-time">{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</div>')

        # 替换表格
        html = html.replace('<tbody id="dept-tbody">', f'<tbody id="dept-tbody">\n{self.render_dept_table(dept_stats)}')
        html = html.replace('<tbody id="rules-tbody">', f'<tbody id="rules-tbody">\n{self.render_rule_details(rules)}')

        # 保存报告
        if output_path:
            self.save_report(html, output_path)

        return html


if __name__ == "__main__":
    # 测试HTML报告生成器
    print("=== HTML报告生成器测试 ===")

    generator = HtmlReportGenerator()

    # 测试数据
    dept_stats = {
        'CARD': {'violation_records': 156, 'violation_rate': 0.235, 'rejection_amount': 890000, 'high_risk_count': 5},
        'PULM': {'violation_records': 134, 'violation_rate': 0.212, 'rejection_amount': 720000, 'high_risk_count': 3},
        'ORTHO': {'violation_records': 98, 'violation_rate': 0.185, 'rejection_amount': 580000, 'medium_risk_count': 4}
    }

    summary = {
        'total_records': 5000,
        'violation_count': 856,
        'total_rejection_amount': 4256800,
        'overall_violation_rate': 0.171
    }

    report = generator.generate_report(dept_stats, [], summary)
    print("报告生成成功，长度:", len(report))