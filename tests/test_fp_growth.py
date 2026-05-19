"""
单元测试：FP-Growth引擎
测试频繁项集挖掘引擎的正确性
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import unittest
from fp_growth_engine import FPGrowthEngine


class TestFPGrowthEngine(unittest.TestCase):
    """测试FP-Growth引擎"""

    def test_simple_itemset_mining(self):
        """测试简单事务集的挖掘结果"""
        transactions = [
            [1, 2, 3],
            [1, 4],
            [2, 5],
            [1, 2, 5],
            [3, 4],
            [1, 2, 4]
        ]

        engine = FPGrowthEngine()
        engine.fit(transactions)

        itemsets = engine.get_frequent_itemsets(min_support=0.3)

        # 应该能挖掘出一些项集
        self.assertGreater(len(itemsets), 0)

        # 检查项集格式
        for itemset in itemsets:
            self.assertIn('items', itemset)
            self.assertIn('support', itemset)
            self.assertIn('length', itemset)

    def test_min_support_boundary(self):
        """测试min_support边界情况"""
        transactions = [
            [1, 2, 3],
            [1, 2],
            [1, 3],
            [2, 3]
        ]

        engine = FPGrowthEngine()
        engine.fit(transactions)

        # 高阈值应该返回少的结果
        itemsets_high = engine.get_frequent_itemsets(min_support=0.8)
        # 低阈值应该返回多的结果
        itemsets_low = engine.get_frequent_itemsets(min_support=0.2)

        self.assertLessEqual(len(itemsets_high), len(itemsets_low))

    def test_empty_transactions(self):
        """测试空事务集处理"""
        engine = FPGrowthEngine()

        with self.assertRaises(ValueError):
            engine.fit([])

    def test_itemset_stats(self):
        """测试项集统计功能"""
        transactions = [
            [1, 2, 3],
            [1, 2, 4],
            [1, 3, 4],
            [2, 3, 4]
        ]

        engine = FPGrowthEngine()
        engine.fit(transactions)

        stats = engine.get_itemset_stats()

        self.assertIn('total_itemsets', stats)
        self.assertIn('avg_support', stats)
        self.assertIn('max_support', stats)
        self.assertIn('length_distribution', stats)


class TestFPGrowthEngineFilters(unittest.TestCase):
    """测试FP-Growth过滤功能"""

    def test_min_length_filter(self):
        """测试最小长度过滤"""
        transactions = [
            [1, 2, 3],
            [1, 2],
            [1],
            [2, 3]
        ]

        engine = FPGrowthEngine()
        engine.fit(transactions)

        itemsets = engine.get_frequent_itemsets(min_support=0.1, min_length=2)

        for itemset in itemsets:
            self.assertGreaterEqual(itemset['length'], 2)

    def test_max_length_filter(self):
        """测试最大长度过滤"""
        transactions = [
            [1, 2, 3],
            [1, 2, 4],
            [1, 2, 3, 4]
        ]

        engine = FPGrowthEngine()
        engine.fit(transactions)

        itemsets = engine.get_frequent_itemsets(min_support=0.1, max_length=3)

        for itemset in itemsets:
            self.assertLessEqual(itemset['length'], 3)


if __name__ == '__main__':
    unittest.main()