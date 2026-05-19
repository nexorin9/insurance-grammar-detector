"""
拒付规则生成器
从频繁项集和结算记录中计算每个组合的条件拒付率，筛选高拒付率规则
"""

from typing import Dict, List, Any, Optional
from pathlib import Path
import json


class RejectionRuleGenerator:
    """拒付规则生成器"""

    def __init__(self, min_rejection_rate: float = 0.3, min_sample_count: int = 20):
        """
        初始化规则生成器

        Args:
            min_rejection_rate: 最小拒付率阈值，默认 0.3
            min_sample_count: 最小样本数量阈值，默认 20
        """
        self.min_rejection_rate = min_rejection_rate
        self.min_sample_count = min_sample_count
        self.rules: List[Dict[str, Any]] = []
        self._rules_by_diagnosis: Dict[int, List[Dict[str, Any]]] = {}
        self._encoding_map: Dict[int, str] = {}  # 编码到原始字符串的映射

    def set_encoding_map(self, encoding_map: Dict[int, str]) -> None:
        """
        设置编码映射

        Args:
            encoding_map: 编码整数到原始字符串编码的映射
        """
        self._encoding_map = encoding_map

    def _decode_itemset(self, itemset: List[int]) -> List[str]:
        """将编码项集解码为原始字符串编码列表"""
        return [self._encoding_map.get(code, str(code)) for code in itemset]

    def calculate_rejection_rate(
        self,
        itemset: List[int],
        records: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        计算某个项集的条件拒付率

        Args:
            itemset: 项集（编码列表）
            records: 结算记录列表

        Returns:
            Dict: 包含 total_count, rejection_count, rejection_rate
        """
        # 解码项集为原始字符串编码
        decoded_itemset = self._decode_itemset(itemset)

        matching_records = []
        for record in records:
            record_items = self._record_to_items(record)
            # 检查项集是否在记录中（使用解码后的原始字符串编码）
            if all(item in record_items for item in decoded_itemset):
                matching_records.append(record)

        total_count = len(matching_records)
        if total_count == 0:
            return {
                'total_count': 0,
                'rejection_count': 0,
                'rejection_rate': 0.0
            }

        rejection_count = sum(
            1 for r in matching_records
            if str(r.get('rejection', '')).strip().upper() == 'Y'
        )

        return {
            'total_count': total_count,
            'rejection_count': rejection_count,
            'rejection_rate': rejection_count / total_count if total_count > 0 else 0.0,
            'matching_records': matching_records
        }

    def _record_to_items(self, record: Dict[str, Any]) -> set:
        """将记录转换为项集"""
        items = set()

        # 添加主诊断（尝试作为整数和字符串添加）
        primary_diag = record.get('primary_diagnosis', '')
        if primary_diag:
            items.add(primary_diag)
            # 也尝试转换为字符串（用于匹配编码的字符串形式）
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
                    # 也尝试添加整数形式（用于匹配编码的整数形式）
                    try:
                        items.add(int(code))
                    except ValueError:
                        pass

        return items

    def generate_rules(
        self,
        frequent_itemsets: List[Dict[str, Any]],
        records: List[Dict[str, Any]],
        min_rejection_rate: float = None,
        min_sample_count: int = None
    ) -> List[Dict[str, Any]]:
        """
        从频繁项集生成拒付规则

        Args:
            frequent_itemsets: FP-Growth 挖掘出的频繁项集
            records: 结算记录列表
            min_rejection_rate: 最小拒付率阈值（覆盖默认值）
            min_sample_count: 最小样本数量阈值（覆盖默认值）

        Returns:
            List[Dict]: 规则列表
        """
        threshold = min_rejection_rate if min_rejection_rate is not None else self.min_rejection_rate
        sample_threshold = min_sample_count if min_sample_count is not None else self.min_sample_count

        self.rules = []

        for itemset_data in frequent_itemsets:
            items = itemset_data['items']
            support = itemset_data['support']

            # 计算拒付率
            stats = self.calculate_rejection_rate(items, records)

            # 检查是否满足阈值
            if stats['total_count'] >= sample_threshold:
                if stats['rejection_rate'] >= threshold:
                    rule = {
                        'itemset': items,
                        'support': support,
                        'total_count': stats['total_count'],
                        'rejection_count': stats['rejection_count'],
                        'rejection_rate': stats['rejection_rate'],
                        'risk_level': self._calculate_risk_level(stats['rejection_rate'])
                    }
                    self.rules.append(rule)

                    # 按诊断分类
                    diagnosis = items[0] if items else None
                    if diagnosis:
                        if diagnosis not in self._rules_by_diagnosis:
                            self._rules_by_diagnosis[diagnosis] = []
                        self._rules_by_diagnosis[diagnosis].append(rule)

        # 按拒付率降序排序
        self.rules.sort(key=lambda x: x['rejection_rate'], reverse=True)

        return self.rules

    def _calculate_risk_level(self, rejection_rate: float) -> str:
        """根据拒付率计算风险等级"""
        if rejection_rate >= 0.6:
            return 'HIGH'
        elif rejection_rate >= 0.4:
            return 'MEDIUM'
        else:
            return 'LOW'

    def filter_high_rejection_rules(
        self,
        rules: List[Dict[str, Any]] = None,
        threshold: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        筛选高拒付率规则

        Args:
            rules: 规则列表（如果为 None，使用内部规则）
            threshold: 拒付率阈值

        Returns:
            List[Dict]: 过滤后的高风险规则
        """
        target_rules = rules if rules is not None else self.rules

        return [
            rule for rule in target_rules
            if rule['rejection_rate'] >= threshold
        ]

    def get_rules_by_diagnosis(self, diagnosis_code: int) -> List[Dict[str, Any]]:
        """获取某个诊断相关的规则"""
        return self._rules_by_diagnosis.get(diagnosis_code, [])

    def get_rules_summary(self) -> Dict[str, Any]:
        """获取规则摘要"""
        if not self.rules:
            return {
                'total_rules': 0,
                'high_risk_count': 0,
                'medium_risk_count': 0,
                'low_risk_count': 0,
                'avg_rejection_rate': 0.0,
                'avg_support': 0.0
            }

        high_risk = [r for r in self.rules if r['risk_level'] == 'HIGH']
        medium_risk = [r for r in self.rules if r['risk_level'] == 'MEDIUM']
        low_risk = [r for r in self.rules if r['risk_level'] == 'LOW']

        return {
            'total_rules': len(self.rules),
            'high_risk_count': len(high_risk),
            'medium_risk_count': len(medium_risk),
            'low_risk_count': len(low_risk),
            'avg_rejection_rate': sum(r['rejection_rate'] for r in self.rules) / len(self.rules),
            'avg_support': sum(r['support'] for r in self.rules) / len(self.rules),
            'high_risk_rules': high_risk[:10]  # 最多返回前10条
        }

    def export_rules(self, output_path: str, rules: List[Dict[str, Any]] = None) -> None:
        """
        导出规则到 JSON 文件

        Args:
            output_path: 输出文件路径
            rules: 要导出的规则（如果为 None，使用内部规则）
        """
        target_rules = rules if rules is not None else self.rules

        # 转换为可序列化的格式
        export_data = []
        for rule in target_rules:
            export_rule = {
                'itemset': rule['itemset'],
                'support': rule['support'],
                'total_count': rule['total_count'],
                'rejection_count': rule['rejection_count'],
                'rejection_rate': rule['rejection_rate'],
                'risk_level': rule['risk_level']
            }
            # 移除不可序列化的字段
            if 'matching_records' in export_rule:
                del export_rule['matching_records']
            export_data.append(export_rule)

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'rules': export_data,
                'summary': self.get_rules_summary()
            }, f, ensure_ascii=False, indent=2)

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

        # 重建分类索引
        self._rules_by_diagnosis = {}
        for rule in self.rules:
            diagnosis = rule['itemset'][0] if rule['itemset'] else None
            if diagnosis:
                if diagnosis not in self._rules_by_diagnosis:
                    self._rules_by_diagnosis[diagnosis] = []
                self._rules_by_diagnosis[diagnosis].append(rule)

        return self.rules


if __name__ == "__main__":
    # 测试规则生成器
    print("=== 拒付规则生成器测试 ===\n")

    # 创建模拟频繁项集
    frequent_itemsets = [
        {'items': [1, 1001], 'support': 0.15},
        {'items': [1, 1002], 'support': 0.12},
        {'items': [2, 1001], 'support': 0.10},
        {'items': [1, 1001, 1002], 'support': 0.08},
    ]

    # 创建模拟结算记录
    records = []
    import random
    random.seed(42)

    for i in range(500):
        # 诊断1 + 操作1001
        if i < 75:  # 15% of 500
            record = {
                'record_id': f'R{i:04d}',
                'primary_diagnosis': 1,
                'secondary_diagnoses': '',
                'operations': '1001',
                'rejection': 'Y' if i < 50 else 'N'  # ~67% rejection
            }
            records.append(record)

        # 诊断1 + 操作1002
        if 75 <= i < 135:  # 12% of 500
            record = {
                'record_id': f'R{i:04d}',
                'primary_diagnosis': 1,
                'secondary_diagnoses': '',
                'operations': '1002',
                'rejection': 'Y' if i < 108 else 'N'  # ~44% rejection
            }
            records.append(record)

        # 诊断2 + 操作1001
        if 135 <= i < 185:  # 10% of 500
            record = {
                'record_id': f'R{i:04d}',
                'primary_diagnosis': 2,
                'secondary_diagnoses': '',
                'operations': '1001',
                'rejection': 'Y' if i < 160 else 'N'  # ~45% rejection
            }
            records.append(record)

    print(f"测试记录数: {len(records)}")

    # 初始化规则生成器
    generator = RejectionRuleGenerator(min_rejection_rate=0.3, min_sample_count=10)

    # 生成规则
    rules = generator.generate_rules(frequent_itemsets, records)

    print(f"\n=== 生成规则 ===")
    print(f"规则总数: {len(rules)}")

    # 获取摘要
    summary = generator.get_rules_summary()
    print(f"高风险规则: {summary['high_risk_count']}")
    print(f"中风险规则: {summary['medium_risk_count']}")
    print(f"低风险规则: {summary['low_risk_count']}")

    # 显示高风险规则
    print(f"\n=== 高风险规则 ===")
    for rule in rules[:5]:
        print(f"  项集: {rule['itemset']}")
        print(f"    支持度: {rule['support']:.4f}")
        print(f"    样本数: {rule['total_count']}")
        print(f"    拒付数: {rule['rejection_count']}")
        print(f"    拒付率: {rule['rejection_rate']:.4f}")
        print(f"    风险等级: {rule['risk_level']}")
        print()

    print("测试完成!")