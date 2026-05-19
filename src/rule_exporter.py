"""
规则导出功能
支持将挖掘出的规则导出为Excel或CSV格式
"""

import csv
import json
from pathlib import Path
from typing import List, Dict, Any, Optional


class RuleExporter:
    """规则导出器"""

    def __init__(self):
        self.rules = []

    def load_rules(self, rules_path: str) -> List[Dict[str, Any]]:
        """加载规则"""
        path = Path(rules_path)
        if not path.exists():
            raise FileNotFoundError(f"Rules file not found: {rules_path}")

        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.rules = data.get('rules', [])
        return self.rules

    def format_rule_row(self, rule: Dict[str, Any]) -> Dict[str, str]:
        """格式化规则行"""
        itemset = rule.get('itemset', [])
        return {
            '诊断编码': itemset[0] if len(itemset) > 0 else '',
            '操作编码': itemset[1] if len(itemset) > 1 else '',
            '支持度': f"{rule.get('support', 0):.4f}",
            '拒付率': f"{rule.get('rejection_rate', 0):.4f}",
            '样本数': str(rule.get('total_count', 0)),
            '拒付数': str(rule.get('rejection_count', 0)),
            '风险等级': rule.get('risk_level', 'UNKNOWN')
        }

    def export_to_csv(self, rules: List[Dict[str, Any]], output_path: str) -> None:
        """导出为CSV格式"""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            if not rules:
                f.write("无规则数据\n")
                return

            fieldnames = ['诊断编码', '操作编码', '支持度', '拒付率', '样本数', '拒付数', '风险等级']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for rule in rules:
                writer.writerow(self.format_rule_row(rule))

    def export_to_excel(self, rules: List[Dict[str, Any]], output_path: str) -> None:
        """导出为Excel格式（需要openpyxl）"""
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
        except ImportError:
            raise ImportError("openpyxl is required for Excel export. Install with: pip install openpyxl")

        wb = Workbook()
        ws = wb.active
        ws.title = "拒付规则"

        # 表头
        headers = ['诊断编码', '操作编码', '支持度', '拒付率', '样本数', '拒付数', '风险等级']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="3498db", end_color="3498db", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")

        # 数据行
        for row_idx, rule in enumerate(rules, 2):
            row_data = self.format_rule_row(rule)
            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=row_data[header])
                cell.alignment = Alignment(horizontal="center")

        wb.save(output_path)

    def export_rules(self, rules: List[Dict[str, Any]], output_path: str, format: str = 'csv') -> None:
        """导出规则（通用接口）"""
        if format == 'csv':
            self.export_to_csv(rules, output_path)
        elif format == 'xlsx':
            self.export_to_excel(rules, output_path)
        else:
            raise ValueError(f"Unsupported format: {format}")


if __name__ == "__main__":
    # 测试规则导出器
    print("=== 规则导出器测试 ===")

    exporter = RuleExporter()

    # 创建测试规则
    test_rules = [
        {
            'itemset': [1, 1001],
            'support': 0.15,
            'rejection_rate': 0.68,
            'total_count': 100,
            'rejection_count': 68,
            'risk_level': 'HIGH'
        },
        {
            'itemset': [1, 1002],
            'support': 0.12,
            'rejection_rate': 0.44,
            'total_count': 80,
            'rejection_count': 35,
            'risk_level': 'MEDIUM'
        }
    ]

    # 测试CSV导出
    csv_path = '/tmp/test_rules.csv'
    exporter.export_to_csv(test_rules, csv_path)
    print(f"CSV导出成功: {csv_path}")

    # 测试Excel导出
    xlsx_path = '/tmp/test_rules.xlsx'
    try:
        exporter.export_to_excel(test_rules, xlsx_path)
        print(f"Excel导出成功: {xlsx_path}")
    except ImportError as e:
        print(f"Excel导出跳过: {e}")