"""
事务序列构建器
将医保结算记录转换为适合频繁项集挖掘的「事务序列」
"""

from typing import Dict, List, Any, Tuple


class TransactionBuilder:
    """事务序列构建器"""

    def __init__(self):
        self.diagnosis_encoding: Dict[str, int] = {}
        self.operation_encoding: Dict[str, int] = {}
        self.reverse_diagnosis: Dict[int, str] = {}
        self.reverse_operation: Dict[int, str] = {}
        self._next_diag_code = 1
        self._next_op_code = 10000  # Start operations at 10000 to avoid collision

    def encode_diagnosis(self, code: str) -> int:
        """
        将诊断编码映射为整数

        Args:
            code: 诊断编码（如 J18.9）

        Returns:
            int: 编码后的整数
        """
        if code not in self.diagnosis_encoding:
            self.diagnosis_encoding[code] = self._next_diag_code
            self.reverse_diagnosis[self._next_diag_code] = code
            self._next_diag_code += 1
        return self.diagnosis_encoding[code]

    def encode_operation(self, code: str) -> int:
        """
        将操作编码映射为整数

        Args:
            code: 操作编码（如 33.41）

        Returns:
            int: 编码后的整数
        """
        if code not in self.operation_encoding:
            self.operation_encoding[code] = self._next_op_code
            self.reverse_operation[self._next_op_code] = code
            self._next_op_code += 1
        return self.operation_encoding[code]

    def transaction_to_tuple(self, diagnosis: str, operations: List[str]) -> Tuple[int, List[int]]:
        """
        将诊断和操作列表转换为事务元组

        Args:
            diagnosis: 主诊断编码
            operations: 操作编码列表

        Returns:
            Tuple[int, List[int]]: (诊断编码, [操作编码列表])
        """
        diag_encoded = self.encode_diagnosis(diagnosis)
        ops_encoded = [self.encode_operation(op) for op in operations if op]
        return (diag_encoded, ops_encoded)

    def build_transactions(self, records: List[Dict[str, Any]]) -> List[Tuple[int, List[int]]]:
        """
        从结算记录构建事务序列

        Args:
            records: 结算记录列表（来自 DataAdapter）

        Returns:
            List[Tuple[int, List[int]]]: 事务列表
            每个事务格式：(主诊断编码, [操作编码列表])
        """
        transactions = []

        for record in records:
            # 获取主诊断
            primary_diag = record.get("primary_diagnosis", "")
            if not primary_diag:
                continue

            # 获取次要诊断
            secondary_diags = []
            if record.get("secondary_diagnoses"):
                for code in record["secondary_diagnoses"].split(";"):
                    code = code.strip()
                    if code:
                        secondary_diags.append(code)

            # 获取操作列表
            operations = []
            if record.get("operations"):
                for code in record["operations"].split(";"):
                    code = code.strip()
                    if code:
                        operations.append(code)

            # 构建主诊断事务
            diag_tuple = self.transaction_to_tuple(primary_diag, operations)
            transactions.append(diag_tuple)

            # 为每个次要诊断也构建事务（如果有的话）
            for sec_diag in secondary_diags:
                sec_tuple = self.transaction_to_tuple(sec_diag, operations)
                transactions.append(sec_tuple)

        return transactions

    def transactions_to_itemsets(self, transactions: List[Tuple[int, List[int]]]) -> List[List[int]]:
        """
        将事务转换为项集列表（用于 FP-Growth）

        Args:
            transactions: 事务列表

        Returns:
            List[List[int]]: 项集列表，每个项集是一个编码列表
        """
        itemsets = []
        for diag_code, op_codes in transactions:
            # 包含诊断编码和所有操作编码
            itemset = [diag_code] + op_codes
            itemsets.append(itemset)
        return itemsets

    def get_diagnosis_name(self, encoded_code: int) -> str:
        """获取编码对应的主诊断"""
        return self.reverse_diagnosis.get(encoded_code, f"未知诊断({encoded_code})")

    def get_operation_name(self, encoded_code: int) -> str:
        """获取编码对应的操作"""
        return self.reverse_operation.get(encoded_code, f"未知操作({encoded_code})")

    def get_encoding_info(self) -> Dict[str, Any]:
        """获取编码映射信息"""
        return {
            "diagnosis_encoding": self.diagnosis_encoding,
            "operation_encoding": self.operation_encoding,
            "diagnosis_count": len(self.diagnosis_encoding),
            "operation_count": len(self.operation_encoding),
        }

    def get_combined_encoding_map(self) -> Dict[int, str]:
        """
        获取组合编码映射（编码整数 -> 原始字符串编码）

        Returns:
            Dict[int, str]: 编码到原始编码的映射
        """
        combined = {}
        for code, encoded in self.diagnosis_encoding.items():
            combined[encoded] = code
        for code, encoded in self.operation_encoding.items():
            combined[encoded] = code
        return combined

    def get_decoding_map(self) -> Dict[int, str]:
        """获取整数编码到原始字符串编码的映射（用于规则匹配）"""
        return self.get_combined_encoding_map()


if __name__ == "__main__":
    # 测试事务构建器
    from data_adapter import DataAdapter
    from pathlib import Path

    adapter = DataAdapter()
    csv_path = "data/insurance_records.csv"

    if Path(csv_path).exists():
        records = adapter.load_csv(csv_path)
        print(f"已加载 {len(records)} 条记录")

        builder = TransactionBuilder()
        transactions = builder.build_transactions(records)

        print(f"构建了 {len(transactions)} 个事务")

        # 显示编码信息
        info = builder.get_encoding_info()
        print(f"\n=== 编码信息 ===")
        print(f"诊断编码数量: {info['diagnosis_count']}")
        print(f"操作编码数量: {info['operation_count']}")

        # 显示前5个事务
        print(f"\n=== 前5个事务 ===")
        for i, (diag, ops) in enumerate(transactions[:5]):
            diag_name = builder.get_diagnosis_name(diag)
            op_names = [builder.get_operation_name(op) for op in ops]
            print(f"事务{i + 1}: {diag_name} + {op_names}")

        # 转换为项集
        itemsets = builder.transactions_to_itemsets(transactions)
        print(f"\n=== 项集示例 ===")
        for i, itemset in enumerate(itemsets[:5]):
            print(f"项集{i + 1}: {itemset}")
    else:
        print(f"测试数据文件不存在: {csv_path}")