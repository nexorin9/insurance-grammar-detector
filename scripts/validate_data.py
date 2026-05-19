"""
数据验证脚本
验证模拟数据质量和覆盖率，确保数据包含足够的诊断+操作组合供挖掘
"""

import csv
import sys
from pathlib import Path
from typing import Dict, List, Any, Tuple
from collections import defaultdict, Counter


def load_csv(file_path: str) -> List[Dict[str, Any]]:
    """加载CSV文件"""
    records = []
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)
    return records


def validate_coverage(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    验证数据覆盖率

    Returns:
        Dict: 包含诊断数、操作数、组合数等覆盖率指标
    """
    diagnosis_set = set()
    operation_set = set()
    diagnosis_operation_pairs = set()

    for record in records:
        primary_diag = record.get('primary_diagnosis', '').strip()
        operations = record.get('operations', '').strip()

        if primary_diag:
            diagnosis_set.add(primary_diag)

        if operations:
            ops = [op.strip() for op in operations.split(';') if op.strip()]
            for op in ops:
                operation_set.add(op)
                if primary_diag:
                    diagnosis_operation_pairs.add((primary_diag, op))

    return {
        'diagnosis_count': len(diagnosis_set),
        'operation_count': len(operation_set),
        'diagnosis_operation_pair_count': len(diagnosis_operation_pairs),
        'diagnoses': sorted(list(diagnosis_set)),
        'operations': sorted(list(operation_set)),
        'pairs': sorted(list(diagnosis_operation_pairs))
    }


def validate_rejection_distribution(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    验证拒付分布

    Returns:
        Dict: 包含总记录数、拒付数、拒付率等
    """
    total = len(records)
    rejected = sum(1 for r in records if r.get('is_rejected', '').strip() == '是')

    rejection_by_dept = defaultdict(lambda: {'total': 0, 'rejected': 0})

    for record in records:
        dept = record.get('dept_code', 'UNKNOWN').strip()
        rejection_by_dept[dept]['total'] += 1
        if record.get('is_rejected', '').strip() == '是':
            rejection_by_dept[dept]['rejected'] += 1

    return {
        'total_records': total,
        'rejected_count': rejected,
        'rejection_rate': rejected / total if total > 0 else 0,
        'by_department': dict(rejection_by_dept)
    }


def validate_dept_balance(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    验证科室分布均衡性

    Returns:
        Dict: 包含各科室记录数、占比等
    """
    dept_counts = Counter(r.get('dept_code', 'UNKNOWN').strip() for r in records)
    total = len(records)

    dept_distribution = {}
    for dept, count in dept_counts.items():
        dept_distribution[dept] = {
            'count': count,
            'percentage': count / total if total > 0 else 0
        }

    return {
        'total_departments': len(dept_counts),
        'department_distribution': dept_distribution
    }


def validate_mining_requirements(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    验证数据是否满足最小挖掘要求

    Returns:
        Dict: 包含是否满足要求、诊断数、操作数等信息
    """
    coverage = validate_coverage(records)

    # 基本要求
    min_diagnoses = 10
    min_operations = 10
    min_pairs = 50

    issues = []
    if coverage['diagnosis_count'] < min_diagnoses:
        issues.append(f"诊断编码数量不足: {coverage['diagnosis_count']} < {min_diagnoses}")
    if coverage['operation_count'] < min_operations:
        issues.append(f"操作编码数量不足: {coverage['operation_count']} < {min_operations}")
    if coverage['diagnosis_operation_pair_count'] < min_pairs:
        issues.append(f"诊断-操作组合数量不足: {coverage['diagnosis_operation_pair_count']} < {min_pairs}")

    # 检查是否有足够的拒付记录
    rejection_dist = validate_rejection_distribution(records)
    min_rejected_records = 20
    if rejection_dist['rejected_count'] < min_rejected_records:
        issues.append(f"拒付记录数量不足: {rejection_dist['rejected_count']} < {min_rejected_records}")

    return {
        'meets_requirements': len(issues) == 0,
        'issues': issues,
        'diagnosis_count': coverage['diagnosis_count'],
        'operation_count': coverage['operation_count'],
        'pair_count': coverage['diagnosis_operation_pair_count'],
        'rejected_count': rejection_dist['rejected_count']
    }


def print_validation_report(records: List[Dict[str, Any]], file_path: str = None) -> None:
    """
    打印完整的验证报告

    Args:
        records: 结算记录列表
        file_path: 数据文件路径（用于显示）
    """
    print("=" * 60)
    print("数据验证报告")
    print("=" * 60)
    if file_path:
        print(f"数据文件: {file_path}")
    print()

    # 1. 基本统计
    total = len(records)
    print(f"【基本统计】")
    print(f"  总记录数: {total}")
    print()

    # 2. 覆盖率验证
    coverage = validate_coverage(records)
    print(f"【覆盖率验证】")
    print(f"  诊断编码数量: {coverage['diagnosis_count']}")
    print(f"  操作编码数量: {coverage['operation_count']}")
    print(f"  诊断-操作组合数: {coverage['diagnosis_operation_pair_count']}")
    print()

    # 3. 拒付分布
    rejection_dist = validate_rejection_distribution(records)
    print(f"【拒付分布】")
    print(f"  总记录数: {rejection_dist['total_records']}")
    print(f"  拒付记录数: {rejection_dist['rejected_count']}")
    print(f"  拒付率: {rejection_dist['rejection_rate']:.2%}")
    print()

    # 4. 科室分布
    dept_dist = validate_dept_balance(records)
    print(f"【科室分布】")
    print(f"  科室数量: {dept_dist['total_departments']}")
    print("  各科室记录数:")
    for dept, info in sorted(dept_dist['department_distribution'].items(), key=lambda x: x[1]['count'], reverse=True):
        print(f"    {dept}: {info['count']} ({info['percentage']:.1%})")
    print()

    # 5. 挖掘要求检查
    mining_req = validate_mining_requirements(records)
    print(f"【挖掘要求检查】")
    if mining_req['meets_requirements']:
        print(f"  ✓ 数据满足最小挖掘要求")
    else:
        print(f"  ✗ 数据不满足最小挖掘要求:")
        for issue in mining_req['issues']:
            print(f"    - {issue}")
    print()

    # 6. 诊断详情
    print(f"【诊断编码列表】")
    for diag in coverage['diagnoses']:
        print(f"    {diag}")
    print()

    # 7. 操作详情
    print(f"【操作编码列表】")
    for op in coverage['operations']:
        print(f"    {op}")
    print()

    print("=" * 60)


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='验证医保结算数据质量和覆盖率')
    parser.add_argument('file', nargs='?', default='data/insurance_records.csv', help='数据文件路径')
    parser.add_argument('--verbose', '-v', action='store_true', help='显示详细信息')

    args = parser.parse_args()

    file_path = args.file

    if not Path(file_path).exists():
        print(f"错误: 文件不存在: {file_path}")
        sys.exit(1)

    print(f"正在验证数据: {file_path}")
    print()

    try:
        records = load_csv(file_path)
        print_validation_report(records, file_path)

        # 检查是否满足挖掘要求
        mining_req = validate_mining_requirements(records)
        if not mining_req['meets_requirements']:
            print("\n警告: 数据可能不足以进行有效的频繁项集挖掘")
            sys.exit(1)

    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()