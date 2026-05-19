"""
性能测试：大规模数据处理
测试处理5000条以上记录的性能
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import time
from data_simulator import generate_patient_records
from transaction_builder import TransactionBuilder
from fp_growth_engine import FPGrowthEngine
from rejection_rule_generator import RejectionRuleGenerator
from rule_engine import RuleEngine


def measure_time(label, func):
    """测量函数执行时间"""
    start = time.time()
    result = func()
    elapsed = time.time() - start
    print(f"  {label}: {elapsed:.2f}秒")
    return result, elapsed


def test_performance():
    """性能测试主函数"""
    print("=" * 60)
    print("性能测试：大规​​模数据处理")
    print("=" * 60)

    # 测试参数
    record_count = 5000

    print(f"\n1. 生成{record_count}条测试记录...")
    records, data_time = measure_time(
        "数据生成",
        lambda: generate_patient_records(n=record_count)
    )
    total_time = data_time

    print(f"\n2. 构建事务序列...")
    builder = TransactionBuilder()
    transactions, trans_time = measure_time(
        "事务构建",
        lambda: builder.build_transactions(records)
    )
    itemsets, trans_time2 = measure_time(
        "事务转换",
        lambda: builder.transactions_to_itemsets(transactions)
    )
    total_time += trans_time + trans_time2

    print(f"\n3. 挖掘频繁项集...")
    engine = FPGrowthEngine()
    engine.fit(itemsets)
    frequent_itemsets, mine_time = measure_time(
        "FP-Growth挖掘",
        lambda: engine.get_frequent_itemsets(min_support=0.03, min_length=2)
    )
    total_time += mine_time

    print(f"\n4. 生成拒付规则...")
    generator = RejectionRuleGenerator(min_rejection_rate=0.3, min_sample_count=20)
    rules, rule_time = measure_time(
        "规则生成",
        lambda: generator.generate_rules(frequent_itemsets, records)
    )
    total_time += rule_time

    print(f"\n5. 检测违规记录...")
    rule_engine = RuleEngine()
    rule_engine.load_rules(generator.export_rules('/tmp/test_rules.json') or '/tmp/test_rules.json')
    matched_records = []
    for record in records:
        explanation = rule_engine.explain_record(record)
        record_with_meta = dict(record)
        record_with_meta.update(explanation)
        matched_records.append(record_with_meta)
    detect_time = time.time() - total_time
    total_time += detect_time
    print(f"  违规检测: {detect_time:.2f}秒")

    print(f"\n" + "=" * 60)
    print(f"总耗时: {total_time:.2f}秒 (目标: <10秒)")

    if total_time < 10:
        print("✓ 性能测试通过")
    else:
        print("✗ 性能测试未通过 (超过10秒)")

    print(f"\n统计数据:")
    print(f"  生成的记录数: {len(records)}")
    print(f"  事务数: {len(transactions)}")
    print(f"  频繁项集数: {len(frequent_itemsets)}")
    print(f"  生成的规则数: {len(rules)}")
    print(f"  违规记录数: {sum(1 for r in matched_records if r.get('has_violation', False))}")

    print("=" * 60)


def test_scalability():
    """可扩展性测试：测试不同数据量的性能"""
    print("\n" + "=" * 60)
    print("可扩展性测试")
    print("=" * 60)

    sizes = [1000, 2000, 5000]
    times = []

    for size in sizes:
        print(f"\n测试数据量: {size}条")

        records = generate_patient_records(n=size)

        start = time.time()

        builder = TransactionBuilder()
        transactions = builder.build_transactions(records)
        itemsets = builder.transactions_to_itemsets(transactions)

        engine = FPGrowthEngine()
        engine.fit(itemsets)
        frequent_itemsets = engine.get_frequent_itemsets(min_support=0.03, min_length=2)

        generator = RejectionRuleGenerator(min_rejection_rate=0.3, min_sample_count=20)
        rules = generator.generate_rules(frequent_itemsets, records)

        elapsed = time.time() - start
        times.append(elapsed)

        print(f"  耗时: {elapsed:.2f}秒")

    # 检查是否接近线性增长
    print("\n时间增长分析:")
    for i in range(1, len(sizes)):
        ratio = times[i] / times[i-1]
        size_ratio = sizes[i] / sizes[i-1]
        print(f"  {sizes[i-1]}->{sizes[i]}: 时间比={ratio:.2f}, 规模比={size_ratio:.2f}")


if __name__ == "__main__":
    test_performance()
    test_scalability()