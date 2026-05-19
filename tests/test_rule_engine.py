"""
单元测试：规则引擎
测试规则引擎的匹配逻辑和性能
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import unittest
import json
import tempfile
from rule_engine import RuleEngine


class TestRuleEngine(unittest.TestCase):
    """测试规则引擎"""

    def setUp(self):
        """设置测试数据"""
        self.engine = RuleEngine()

        # 创建测试规则
        self.rules = [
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

        # 保存到临时文件
        self.temp_dir = tempfile.mkdtemp()
        self.rules_path = os.path.join(self.temp_dir, 'test_rules.json')
        with open(self.rules_path, 'w', encoding='utf-8') as f:
            json.dump({'rules': self.rules}, f)

        self.engine.load_rules(self.rules_path)

    def tearDown(self):
        """清理测试数据"""
        import shutil
        shutil.rmtree(self.temp_dir)

    def test_single_record_matching(self):
        """测试单条记录匹配多个规则"""
        record = {
            'record_id': 'R001',
            'primary_diagnosis': 1,
            'secondary_diagnoses': '',
            'operations': '1001',
            'rejection': 'Y'
        }

        matched = self.engine.get_matched_rules(record)
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0]['itemset'], [1, 1001])

    def test_no_matching(self):
        """测试无匹配情况的处理"""
        record = {
            'record_id': 'R002',
            'primary_diagnosis': 3,
            'secondary_diagnoses': '',
            'operations': '9999',
            'rejection': 'N'
        }

        matched = self.engine.get_matched_rules(record)
        self.assertEqual(len(matched), 0)

    def test_rule_priority_sorting(self):
        """测试规则优先级排序"""
        record = {
            'record_id': 'R003',
            'primary_diagnosis': 1,
            'secondary_diagnoses': '',
            'operations': '1001;1002',
            'rejection': 'Y'
        }

        matched = self.engine.get_matched_rules(record)
        self.assertEqual(len(matched), 2)
        # 应该按拒付率降序排列
        self.assertGreaterEqual(matched[0]['rejection_rate'], matched[1]['rejection_rate'])

    def test_batch_check(self):
        """测试批量检测"""
        records = [
            {'record_id': 'R001', 'primary_diagnosis': 1, 'operations': '1001'},
            {'record_id': 'R002', 'primary_diagnosis': 2, 'operations': '1003'},
            {'record_id': 'R003', 'primary_diagnosis': 1, 'operations': '1002'}
        ]

        results = self.engine.batch_check(records)

        self.assertEqual(len(results), 3)
        self.assertTrue(results[0]['has_violation'])
        self.assertFalse(results[1]['has_violation'])
        self.assertTrue(results[2]['has_violation'])

    def test_check_record(self):
        """测试check_record方法"""
        record_with_rule = {
            'record_id': 'R001',
            'primary_diagnosis': 1,
            'operations': '1001'
        }

        record_without_rule = {
            'record_id': 'R002',
            'primary_diagnosis': 3,
            'operations': '9999'
        }

        self.assertTrue(self.engine.check_record(record_with_rule))
        self.assertFalse(self.engine.check_record(record_without_rule))


class TestRuleEngineEdgeCases(unittest.TestCase):
    """边界情况测试"""

    def test_empty_rules(self):
        """测试空规则列表"""
        engine = RuleEngine()

        record = {
            'record_id': 'R001',
            'primary_diagnosis': 1,
            'operations': '1001'
        }

        matched = engine.get_matched_rules(record)
        self.assertEqual(len(matched), 0)

    def test_missing_fields(self):
        """测试缺失字段的处理"""
        engine = RuleEngine()

        record = {
            'record_id': 'R001'
            # 缺少 primary_diagnosis 和 operations
        }

        # 不应该抛出异常
        matched = engine.get_matched_rules(record)
        self.assertEqual(len(matched), 0)

    def test_rejection_rate_filter(self):
        """测试拒付率过滤"""
        temp_dir = tempfile.mkdtemp()
        rules_path = os.path.join(temp_dir, 'rules.json')

        rules = [
            {'itemset': [1, 1001], 'rejection_rate': 0.7, 'risk_level': 'HIGH'},
            {'itemset': [1, 1002], 'rejection_rate': 0.3, 'risk_level': 'LOW'}
        ]

        with open(rules_path, 'w', encoding='utf-8') as f:
            json.dump({'rules': rules}, f)

        engine = RuleEngine()
        engine.load_rules(rules_path)

        record = {'record_id': 'R001', 'primary_diagnosis': 1, 'operations': '1001;1002'}

        # 默认不过滤
        matched = engine.get_matched_rules(record, min_rejection_rate=None)
        self.assertEqual(len(matched), 2)

        # 高阈值过滤
        matched = engine.get_matched_rules(record, min_rejection_rate=0.5)
        self.assertEqual(len(matched), 1)

        import shutil
        shutil.rmtree(temp_dir)


if __name__ == '__main__':
    unittest.main()