"""
集成测试：完整分析流程
测试从数据加载→规则挖掘→违规检测→报告生成的完整流程
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import unittest
import tempfile
import json
from pathlib import Path

from data_simulator import generate_patient_records
from transaction_builder import TransactionBuilder
from fp_growth_engine import FPGrowthEngine
from rejection_rule_generator import RejectionRuleGenerator
from rule_engine import RuleEngine
from dept_report_generator import DeptReportGenerator


class TestIntegration(unittest.TestCase):
    """集成测试"""

    def setUp(self):
        """准备测试数据"""
        self.temp_dir = tempfile.mkdtemp()

        # 生成测试数据
        self.data_path = os.path.join(self.temp_dir, 'test_data.csv')
        self.rules_path = os.path.join(self.temp_dir, 'rules.json')

        self.records = generate_patient_records(n=500)
        import csv
        with open(self.data_path, 'w', newline='', encoding='utf-8') as f:
            fieldnames = list(self.records[0].keys())
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.records)

    def tearDown(self):
        """清理测试数据"""
        import shutil
        shutil.rmtree(self.temp_dir)

    def test_full_pipeline(self):
        """测试完整分析流程"""

        # 1. 构建事务
        builder = TransactionBuilder()
        transactions = builder.build_transactions(self.records)
        itemsets = builder.transactions_to_itemsets(transactions)

        self.assertGreater(len(itemsets), 0)

        # 2. 挖掘频繁项集
        engine = FPGrowthEngine()
        engine.fit(itemsets)
        frequent_itemsets = engine.get_frequent_itemsets(min_support=0.05, min_length=2)

        # 3. 生成规则
        generator = RejectionRuleGenerator(min_rejection_rate=0.3, min_sample_count=10)
        rules = generator.generate_rules(frequent_itemsets, self.records)

        # 保存规则
        if rules:
            generator.export_rules(self.rules_path)

        # 4. 检测违规
        rule_engine = RuleEngine()
        if rules:
            rule_engine.load_rules(self.rules_path)

        matched_records = []
        for record in self.records:
            explanation = rule_engine.explain_record(record)
            record_with_meta = dict(record)
            record_with_meta.update(explanation)
            matched_records.append(record_with_meta)

        # 5. 生成报告
        report_gen = DeptReportGenerator()
        report_gen.aggregate_by_dept(matched_records)
        report_gen.calculate_dept_stats()
        report = report_gen.format_dept_report()

        self.assertIsNotNone(report)
        self.assertIn('科室', report)

    def test_data_with_no_rejections(self):
        """测试无拒付数据的处理"""
        # 创建无拒付的测试数据
        records = []
        for i in range(100):
            records.append({
                'record_id': f'R{i:04d}',
                'patient_id': f'PT{i:06d}',
                'primary_diagnosis': 'J18.900',
                'secondary_diagnoses': '',
                'operations': '89.700',
                'dept_code': 'PULM',
                'doctor_id': 'DR1001',
                'record_date': '2025-01-01',
                'total_fee': 3000.0,
                'rejection_amount': 0,
                'is_rejected': '否',
                'rejection_reason': ''
            })

        builder = TransactionBuilder()
        transactions = builder.build_transactions(records)
        itemsets = builder.transactions_to_itemsets(transactions)

        engine = FPGrowthEngine()
        engine.fit(itemsets)
        frequent_itemsets = engine.get_frequent_itemsets(min_support=0.05, min_length=2)

        generator = RejectionRuleGenerator(min_rejection_rate=0.3, min_sample_count=5)
        rules = generator.generate_rules(frequent_itemsets, records)

        # 无拒付情况下规则可能为空
        self.assertIsInstance(rules, list)


if __name__ == '__main__':
    unittest.main()