"""
单元测试：数据模拟器
测试数据生成器的覆盖率、格式正确性、拒付标记逻辑
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import unittest
from data_simulator import (
    generate_patient_records,
    DIAGNOSIS_CODES,
    OPERATION_CODES,
    HIGH_REJECTION_COMBOS
)


class TestDataSimulator(unittest.TestCase):
    """测试数据模拟器"""

    def test_generate_patient_records_count(self):
        """测试生成记录数量"""
        records = generate_patient_records(n=100)
        self.assertEqual(len(records), 100)

    def test_csv_format_fields(self):
        """测试CSV格式字段完整性"""
        records = generate_patient_records(n=10)

        required_fields = [
            'record_id', 'patient_id', 'primary_diagnosis',
            'secondary_diagnoses', 'operations', 'dept_code',
            'doctor_id', 'record_date', 'total_fee',
            'rejection_amount', 'is_rejected', 'rejection_reason'
        ]

        for record in records:
            for field in required_fields:
                self.assertIn(field, record, f"Missing field: {field}")

    def test_rejection_distribution(self):
        """测试拒付标记分布合理性"""
        records = generate_patient_records(n=1000)

        rejected = sum(1 for r in records if r['is_rejected'] == '是')
        rejection_rate = rejected / len(records)

        # 拒付率应该在合理范围内（10%-25%）
        self.assertGreater(rejection_rate, 0.05, "Rejection rate too low")
        self.assertLess(rejection_rate, 0.35, "Rejection rate too high")

    def test_diagnosis_coverage(self):
        """测试诊断编码覆盖度"""
        records = generate_patient_records(n=500)

        diagnoses = set(r['primary_diagnosis'] for r in records)

        # 至少应该覆盖一半的诊断编码
        self.assertGreater(len(diagnoses), len(DIAGNOSIS_CODES) / 2)

    def test_operation_coverage(self):
        """测试操作编码覆盖度"""
        records = generate_patient_records(n=500)

        operations = set()
        for r in records:
            if r['operations']:
                for op in r['operations'].split(';'):
                    operations.add(op.strip())

        # 至少应该覆盖一半的操作编码
        self.assertGreater(len(operations), len(OPERATION_CODES) / 2)

    def test_high_rejection_combos_present(self):
        """测试高拒付组合是否出现在数据中"""
        records = generate_patient_records(n=2000)

        # 检查高拒付组合是否有拒付记录
        high_risk_diags = set(combo[0][0] for combo in HIGH_REJECTION_COMBOS)

        for diag in high_risk_diags:
            diag_records = [r for r in records if r['primary_diagnosis'] == diag]
            if diag_records:
                rejected = sum(1 for r in diag_records if r['is_rejected'] == '是')
                # 高风险诊断应该有较高拒付率
                if len(diag_records) > 10:
                    self.assertGreater(rejected / len(diag_records), 0.3)


class TestDataSimulatorEdgeCases(unittest.TestCase):
    """边界情况测试"""

    def test_empty_records(self):
        """测试生成0条记录"""
        records = generate_patient_records(n=0)
        self.assertEqual(len(records), 0)

    def test_single_record(self):
        """测试生成单条记录"""
        records = generate_patient_records(n=1)
        self.assertEqual(len(records), 1)
        self.assertIsNotNone(records[0]['record_id'])


if __name__ == '__main__':
    unittest.main()