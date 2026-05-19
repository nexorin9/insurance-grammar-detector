"""
规则引擎
输入新结算记录，检测是否匹配高拒付模式，输出匹配规则列表
"""

from typing import Dict, List, Any, Optional
from pathlib import Path
import json


class RuleEngine:
    """规则引擎：检测结算记录是否匹配高拒付模式"""

    def __init__(self):
        self.rules: List[Dict[str, Any]] = []
        self._rules_by_diagnosis: Dict[int, List[Dict[str, Any]]] = {}
        self._encoding_map: Dict[int, str] = {}

    def set_encoding_map(self, encoding_map: Dict[int, str]):
        """
        设置编码映射（用于规则解释）

        Args:
            encoding_map: 编码到原始编码的映射字典
        """
        self._encoding_map = encoding_map

    def load_rules(self, rules_path: str) -> List[Dict[str, Any]]:
        """
        从 JSON 文件加载规则

        Args:
            rules_path: 规则文件路径

        Returns:
            List[Dict]: 规则列表
        """
        with open(rules_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.rules = data.get('rules', [])

        # 分类索引
        self._rules_by_diagnosis = {}
        for rule in self.rules:
            diagnosis = rule['itemset'][0] if rule['itemset'] else None
            if diagnosis is not None:
                if diagnosis not in self._rules_by_diagnosis:
                    self._rules_by_diagnosis[diagnosis] = []
                self._rules_by_diagnosis[diagnosis].append(rule)

        return self.rules

    def _record_to_items(self, record: Dict[str, Any]) -> set:
        """将记录转换为项集"""
        items = set()

        # 添加主诊断
        primary_diag = record.get('primary_diagnosis', '')
        if primary_diag:
            items.add(primary_diag)
            items.add(str(primary_diag))

        # 添加次要诊断
        secondary_diags = record.get('secondary_diagnoses', '')
        if secondary_diags:
            for code in secondary_diags.split(';'):
                code = code.strip()
                if code:
                    items.add(code)

        # 添加操作
        operations = record.get('operations', '')
        if operations:
            for code in operations.split(';'):
                code = code.strip()
                if code:
                    items.add(code)
                    try:
                        items.add(int(code))
                    except ValueError:
                        pass

        return items

    def check_record(self, record: Dict[str, Any]) -> bool:
        """
        检查单条记录是否匹配任意规则

        Args:
            record: 结算记录

        Returns:
            bool: 是否匹配任意规则
        """
        return len(self.get_matched_rules(record)) > 0

    def get_matched_rules(
        self,
        record: Dict[str, Any],
        min_rejection_rate: float = None
    ) -> List[Dict[str, Any]]:
        """
        获取记录匹配的所有规则

        Args:
            record: 结算记录
            min_rejection_rate: 可选的最小拒付率过滤

        Returns:
            List[Dict]: 匹配的规则列表
        """
        if not self.rules:
            return []

        record_items = self._record_to_items(record)
        matched = []

        for rule in self.rules:
            # 拒付率过滤
            if min_rejection_rate is not None:
                if rule['rejection_rate'] < min_rejection_rate:
                    continue

            # 检查项集是否都在记录中
            rule_items = rule['itemset']
            if all(item in record_items for item in rule_items):
                matched.append(rule)

        # 按拒付率降序排序
        matched.sort(key=lambda x: x['rejection_rate'], reverse=True)
        return matched

    def get_rule_explanation(self, rule: Dict[str, Any]) -> str:
        """
        生成规则的人类可读解释

        Args:
            rule: 规则字典

        Returns:
            str: 中文解释文本
        """
        itemset = rule['itemset']
        rejection_rate = rule['rejection_rate']
        total_count = rule['total_count']
        risk_level = rule.get('risk_level', 'UNKNOWN')

        # 解析项集
        parts = []
        for item in itemset:
            if item in self._encoding_map:
                parts.append(self._encoding_map[item])
            else:
                parts.append(f"操作编码{item}")

        item_str = " + ".join(parts)

        risk_emoji = {
            'HIGH': '🔴',
            'MEDIUM': '🟡',
            'LOW': '🟢'
        }.get(risk_level, '⚪')

        return (
            f"{risk_emoji} {item_str}\n"
            f"   拒付率: {rejection_rate:.1%} ({rule['rejection_count']}/{total_count}笔)\n"
            f"   风险等级: {risk_level}"
        )

    def explain_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        解释单条记录的匹配情况

        Args:
            record: 结算记录

        Returns:
            Dict: 解释结果
        """
        matched = self.get_matched_rules(record)

        if not matched:
            return {
                'has_violation': False,
                'matched_count': 0,
                'explanations': [],
                'highest_risk': None
            }

        explanations = [self.get_rule_explanation(rule) for rule in matched]

        return {
            'has_violation': True,
            'matched_count': len(matched),
            'explanations': explanations,
            'highest_risk': matched[0] if matched else None,
            'record_id': record.get('record_id', 'UNKNOWN')
        }

    def batch_check(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        批量检查记录

        Args:
            records: 结算记录列表

        Returns:
            List[Dict]: 每条记录的检查结果
        """
        return [self.explain_record(record) for record in records]

    def get_rules_summary(self) -> Dict[str, Any]:
        """获取规则摘要"""
        if not self.rules:
            return {
                'total_rules': 0,
                'high_risk_count': 0,
                'medium_risk_count': 0,
                'low_risk_count': 0,
                'avg_rejection_rate': 0.0
            }

        high_risk = [r for r in self.rules if r.get('risk_level') == 'HIGH']
        medium_risk = [r for r in self.rules if r.get('risk_level') == 'MEDIUM']
        low_risk = [r for r in self.rules if r.get('risk_level') == 'LOW']

        return {
            'total_rules': len(self.rules),
            'high_risk_count': len(high_risk),
            'medium_risk_count': len(medium_risk),
            'low_risk_count': len(low_risk),
            'avg_rejection_rate': sum(r['rejection_rate'] for r in self.rules) / len(self.rules)
        }


if __name__ == "__main__":
    # 测试规则引擎
    print("=== 规则引擎测试 ===\n")

    # 创建模拟规则
    rules = [
        {
            'itemset': [1, 1001],
            'support': 0.15,
            'total_count': 100,
            'rejection_count': 68,
            'rejection_rate': 0.68,
            'risk_level': 'HIGH'
        },
        {
            'itemset': [1, 1002],
            'support': 0.12,
            'total_count': 80,
            'rejection_count': 35,
            'rejection_rate': 0.44,
            'risk_level': 'MEDIUM'
        },
        {
            'itemset': [2, 1001],
            'support': 0.10,
            'total_count': 50,
            'rejection_count': 10,
            'rejection_rate': 0.20,
            'risk_level': 'LOW'
        }
    ]

    # 保存临时规则文件
    import tempfile
    import os
    temp_dir = tempfile.mkdtemp()
    rules_path = os.path.join(temp_dir, 'test_rules.json')
    with open(rules_path, 'w', encoding='utf-8') as f:
        json.dump({'rules': rules}, f)

    # 初始化引擎
    engine = RuleEngine()
    engine.load_rules(rules_path)

    # 测试记录
    test_records = [
        {
            'record_id': 'R001',
            'primary_diagnosis': 1,
            'secondary_diagnoses': '',
            'operations': '1001',
            'rejection': 'Y'
        },
        {
            'record_id': 'R002',
            'primary_diagnosis': 2,
            'secondary_diagnoses': '',
            'operations': '1003',  # 不匹配任何规则
            'rejection': 'N'
        }
    ]

    print("=== 单条记录检查 ===")
    for record in test_records:
        result = engine.explain_record(record)
        print(f"\n记录 {record['record_id']}:")
        print(f"  违规: {result['has_violation']}")
        print(f"  匹配规则数: {result['matched_count']}")
        if result['has_violation']:
            print("  Highest risk rule:")
            print(result['explanations'][0])

    print("\n=== 批量检查 ===")
    results = engine.batch_check(test_records)
    violations = sum(1 for r in results if r['has_violation'])
    print(f"总记录数: {len(results)}")
    print(f"违规记录数: {violations}")

    print("\n测试完成!")

    # 清理
    import shutil
    shutil.rmtree(temp_dir)