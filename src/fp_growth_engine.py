"""
FP-Growth频繁项集挖掘引擎
使用mlxtend库实现FP-Growth算法，从事务序列中挖掘高支持度的诊断+操作组合
"""

from typing import List, Dict, Any, Tuple
from mlxtend.frequent_patterns import fpgrowth
from mlxtend.preprocessing import TransactionEncoder
import pandas as pd


class FPGrowthEngine:
    """FP-Growth频繁项集挖掘引擎"""

    def __init__(self):
        self.transactions: List[List[int]] = []
        self.frequent_itemsets_df: pd.DataFrame = None
        self.encoding_map: Dict[int, str] = {}  # 编码到原始编码的映射
        self.reverse_map: Dict[str, int] = {}   # 原始编码到编码的映射

    def set_encoding_map(self, encoding_map: Dict[int, str]):
        """
        设置编码映射（用于结果解释）

        Args:
            encoding_map: 编码到原始编码的映射字典
        """
        self.encoding_map = encoding_map
        self.reverse_map = {v: k for k, v in encoding_map.items()}

    def fit(self, transactions: List[List[int]]) -> None:
        """
        从事务序列训练FP-Growth模型

        Args:
            transactions: 事务列表，每个事务是一个编码列表
                         例如: [[1, 2, 3], [1, 4], [2, 5]]
        """
        if not transactions:
            raise ValueError("事务列表不能为空")

        self.transactions = transactions

        # 使用TransactionEncoder将事务转换为one-hot格式
        te = TransactionEncoder()
        te_ary = te.fit(transactions).transform(transactions)

        # 转换为DataFrame
        df = pd.DataFrame(te_ary, columns=te.columns_)

        # 保存列名映射（原始编码）
        self._te = te

        # 执行FP-Growth挖掘
        self.frequent_itemsets_df = fpgrowth(
            df,
            min_support=0.01,  # 初始阈值设低，后续过滤
            use_colnames=True
        )

        # 将frozenset转换回列表以便处理
        self.frequent_itemsets_df['itemsets'] = self.frequent_itemsets_df['itemsets'].apply(list)

    def get_frequent_itemsets(
        self,
        min_support: float = 0.05,
        min_length: int = 1,
        max_length: int = None
    ) -> List[Dict[str, Any]]:
        """
        获取满足最小支持度阈值的频繁项集

        Args:
            min_support: 最小支持度（0-1之间）
            min_length: 最小项集长度
            max_length: 最大项集长度（None表示不限制）

        Returns:
            List[Dict]: 频繁项集列表，每个元素包含:
                       - items: 项列表
                       - support: 支持度
                       - length: 项集长度
        """
        if self.frequent_itemsets_df is None:
            raise ValueError("请先调用fit()方法训练模型")

        # 过滤支持度
        filtered = self.frequent_itemsets_df[
            self.frequent_itemsets_df['support'] >= min_support
        ].copy()

        # 过滤长度
        if min_length > 1:
            filtered = filtered[filtered['itemsets'].apply(len) >= min_length]

        if max_length is not None:
            filtered = filtered[filtered['itemsets'].apply(len) <= max_length]

        # 转换为字典列表
        result = []
        for _, row in filtered.iterrows():
            items = row['itemsets']
            # 检查是否包含诊断编码（通常是单个诊断开头）
            has_diagnosis = any(item in self.reverse_map for item in items)

            result.append({
                'items': items,
                'support': float(row['support']),
                'length': len(items),
                'has_diagnosis': has_diagnosis
            })

        # 按支持度降序排序
        result.sort(key=lambda x: x['support'], reverse=True)

        return result

    def get_itemset_stats(self) -> Dict[str, Any]:
        """
        获取频繁项集统计信息

        Returns:
            Dict: 统计信息字典
        """
        if self.frequent_itemsets_df is None:
            raise ValueError("请先调用fit()方法训练模型")

        lengths = self.frequent_itemsets_df['itemsets'].apply(len)

        return {
            'total_itemsets': len(self.frequent_itemsets_df),
            'avg_support': float(self.frequent_itemsets_df['support'].mean()),
            'max_support': float(self.frequent_itemsets_df['support'].max()),
            'min_support': float(self.frequent_itemsets_df['support'].min()),
            'avg_length': float(lengths.mean()),
            'max_length': int(lengths.max()),
            'min_length': int(lengths.min()),
            'support_distribution': {
                '0.01-0.05': int(((self.frequent_itemsets_df['support'] >= 0.01) &
                                  (self.frequent_itemsets_df['support'] < 0.05)).sum()),
                '0.05-0.10': int(((self.frequent_itemsets_df['support'] >= 0.05) &
                                  (self.frequent_itemsets_df['support'] < 0.10)).sum()),
                '0.10-0.20': int(((self.frequent_itemsets_df['support'] >= 0.10) &
                                  (self.frequent_itemsets_df['support'] < 0.20)).sum()),
                '0.20+': int((self.frequent_itemsets_df['support'] >= 0.20).sum()),
            },
            'length_distribution': {
                str(i): int((lengths == i).sum())
                for i in range(1, int(lengths.max()) + 1)
            }
        }

    def get_diagnosis_operation_pairs(
        self,
        min_support: float = 0.05
    ) -> List[Dict[str, Any]]:
        """
        获取诊断+操作配对（专门用于医保语法检测）

        Args:
            min_support: 最小支持度

        Returns:
            List[Dict]: 诊断+操作配对列表
        """
        frequent_items = self.get_frequent_itemsets(
            min_support=min_support,
            min_length=2  # 至少包含诊断+一个操作
        )

        pairs = []
        for itemset_data in frequent_items:
            items = itemset_data['items']
            support = itemset_data['support']

            # 分离诊断和操作
            diagnoses = []
            operations = []

            for item in items:
                if item in self.reverse_map:  # 这是一个诊断编码
                    diagnoses.append(item)
                else:  # 这是一个操作编码
                    operations.append(item)

            # 只保留有效的诊断+操作组合
            if diagnoses and operations:
                for diag in diagnoses:
                    for op in operations:
                        pairs.append({
                            'diagnosis': diag,
                            'operation': op,
                            'support': support,
                            'itemset': items
                        })

        return pairs

    def decode_itemset(self, itemset: List[int]) -> Dict[str, Any]:
        """
        将编码项集解码为原始编码

        Args:
            itemset: 编码列表

        Returns:
            Dict: 解码后的信息
        """
        diagnoses = []
        operations = []

        for item in itemset:
            if item in self.encoding_map:
                diagnoses.append(self.encoding_map[item])
            else:
                operations.append(str(item))

        return {
            'diagnoses': diagnoses,
            'operations': operations,
            'raw_itemset': itemset
        }


if __name__ == "__main__":
    # 测试FP-Growth引擎
    print("=== FP-Growth引擎测试 ===\n")

    # 创建测试事务
    test_transactions = [
        [1, 2, 3],   # 诊断1 + 操作2 + 操作3
        [1, 4],      # 诊断1 + 操作4
        [2, 5],      # 诊断2 + 操作5
        [1, 2, 5],   # 诊断1 + 操作2 + 操作5
        [3, 4],      # 诊断3 + 操作4
        [1, 2, 4],   # 诊断1 + 操作2 + 操作4
        [2, 3, 5],   # 诊断2 + 操作3 + 操作5
        [1, 3, 4],   # 诊断1 + 操作3 + 操作4
        [2, 4],      # 诊断2 + 操作4
        [1, 5],      # 诊断1 + 操作5
    ]

    # 初始化引擎
    engine = FPGrowthEngine()

    # 设置编码映射（模拟数据）
    test_encoding = {
        1: "J18.900",  # 肺炎
        2: "I10.x00",  # 高血压
        3: "E11.900",  # 糖尿病
    }
    engine.set_encoding_map(test_encoding)

    # 训练模型
    print("训练FP-Growth模型...")
    engine.fit(test_transactions)

    # 获取统计信息
    stats = engine.get_itemset_stats()
    print(f"\n=== 频繁项集统计 ===")
    print(f"总项集数: {stats['total_itemsets']}")
    print(f"平均支持度: {stats['avg_support']:.4f}")
    print(f"最大支持度: {stats['max_support']:.4f}")
    print(f"长度分布: {stats['length_distribution']}")

    # 获取频繁项集
    print(f"\n=== 频繁项集 (min_support=0.2) ===")
    itemsets = engine.get_frequent_itemsets(min_support=0.2)
    for itemset in itemsets:
        decoded = engine.decode_itemset(itemset['items'])
        print(f"项集: {decoded['diagnoses']} + {decoded['operations']}")
        print(f"  支持度: {itemset['support']:.4f}, 长度: {itemset['length']}")

    print("\n测试完成!")