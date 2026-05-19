"""
医保结算「语法」检测器 - Python核心模块入口
整合数据适配层、FP-Growth引擎、规则引擎、报告生成器
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional

# 导入项目模块
from data_adapter import DataAdapter
from transaction_builder import TransactionBuilder
from fp_growth_engine import FPGrowthEngine
from rejection_rule_generator import RejectionRuleGenerator
from rule_engine import RuleEngine
from dept_report_generator import DeptReportGenerator


class InsuranceGrammarDetector:
    """医保结算「语法」检测器主类"""

    def __init__(
        self,
        min_support: float = 0.03,
        min_rejection_rate: float = 0.3,
        min_sample_count: int = 20
    ):
        self.min_support = min_support
        self.min_rejection_rate = min_rejection_rate
        self.min_sample_count = min_sample_count

        # 初始化各组件
        self.data_adapter = DataAdapter()
        self.transaction_builder = TransactionBuilder()
        self.fp_engine = FPGrowthEngine()
        self.rule_generator = RejectionRuleGenerator(
            min_rejection_rate=min_rejection_rate,
            min_sample_count=min_sample_count
        )
        self.rule_engine = RuleEngine()
        self.dept_report_generator = DeptReportGenerator()

        self.records: List[Dict[str, Any]] = []
        self.rules: List[Dict[str, Any]] = []
        self.matched_records: List[Dict[str, Any]] = []

    def load_data(self, input_path: str) -> List[Dict[str, Any]]:
        """
        加载结算数据

        Args:
            input_path: 数据文件路径（CSV 或 JSON）

        Returns:
            List[Dict]: 结算记录列表
        """
        print(f"正在加载数据: {input_path}")

        if input_path.endswith('.csv'):
            self.records = self.data_adapter.load_csv(input_path)
        elif input_path.endswith('.json'):
            self.records = self.data_adapter.load_json(input_path)
        else:
            raise ValueError(f"不支持的文件格式: {input_path}")

        print(f"已加载 {len(self.records)} 条记录")
        return self.records

    def load_rules(self, rules_path: str) -> List[Dict[str, Any]]:
        """
        加载拒付规则

        Args:
            rules_path: 规则文件路径

        Returns:
            List[Dict]: 规则列表
        """
        print(f"正在加载规则: {rules_path}")
        self.rules = self.rule_engine.load_rules(rules_path)
        print(f"已加载 {len(self.rules)} 条规则")
        return self.rules

    def build_transactions(self) -> List[List[int]]:
        """
        构建事务序列

        Returns:
            List[List[int]]: 项集列表
        """
        print("正在构建事务序列...")
        transactions = self.transaction_builder.build_transactions(self.records)
        itemsets = self.transaction_builder.transactions_to_itemsets(transactions)
        print(f"已构建 {len(itemsets)} 个事务项集")
        return itemsets

    def mine_rules(
        self,
        min_support: float = None,
        output_path: str = None
    ) -> List[Dict[str, Any]]:
        """
        挖掘拒付规则

        Args:
            min_support: 最小支持度（如果为 None，使用默认值）
            output_path: 规则输出路径（可选）

        Returns:
            List[Dict]: 规则列表
        """
        threshold = min_support if min_support is not None else self.min_support
        print(f"正在挖掘频繁项集 (min_support={threshold})...")

        # 构建事务
        itemsets = self.build_transactions()

        # 训练 FP-Growth
        self.fp_engine.fit(itemsets)

        # 获取频繁项集
        frequent_itemsets = self.fp_engine.get_frequent_itemsets(
            min_support=threshold,
            min_length=2  # 至少包含诊断+操作
        )
        print(f"发现 {len(frequent_itemsets)} 个频繁项集")

        # 生成规则
        print(f"正在生成拒付规则 (min_rejection_rate={self.min_rejection_rate})...")

        # 设置编码映射到规则生成器
        self.rule_generator.set_encoding_map(
            self.transaction_builder.get_combined_encoding_map()
        )

        self.rules = self.rule_generator.generate_rules(
            frequent_itemsets,
            self.records
        )
        print(f"生成了 {len(self.rules)} 条拒付规则")

        # 导出规则（可选）
        if output_path:
            self.rule_generator.export_rules(output_path)
            print(f"规则已保存到: {output_path}")

        # 设置编码映射到规则引擎
        encoding_info = self.transaction_builder.get_encoding_info()
        combined_map = {}
        for code, encoded in encoding_info.get('diagnosis_encoding', {}).items():
            combined_map[encoded] = code
        for code, encoded in encoding_info.get('operation_encoding', {}).items():
            combined_map[encoded] = code
        self.rule_engine.set_encoding_map(combined_map)

        return self.rules

    def detect_violations(self) -> List[Dict[str, Any]]:
        """
        检测违规记录

        Returns:
            List[Dict]: 包含违规信息的记录列表
        """
        print(f"正在检测违规记录...")

        # 检查是否有规则
        if not self.rules:
            print("警告: 没有加载规则，跳过检测")
            return []

        # 批量检测
        self.matched_records = []
        for record in self.records:
            # 添加费用和拒付金额信息
            record_with_meta = dict(record)
            if 'total_fee' not in record_with_meta:
                record_with_meta['total_fee'] = 0.0
            if 'rejection_amount' not in record_with_meta:
                record_with_meta['rejection_amount'] = 0.0

            # 获取匹配结果
            explanation = self.rule_engine.explain_record(record)
            record_with_meta.update(explanation)

            self.matched_records.append(record_with_meta)

        # 统计
        violation_count = sum(1 for r in self.matched_records if r.get('has_violation', False))
        print(f"检测完成: {violation_count}/{len(self.matched_records)} 条违规记录")

        return self.matched_records

    def generate_report(self, include_details: bool = False) -> str:
        """
        生成科室报告

        Args:
            include_details: 是否包含详细规则列表

        Returns:
            str: 格式化的报告文本
        """
        print("正在生成科室报告...")

        # 聚合科室数据
        self.dept_report_generator.aggregate_by_dept(self.matched_records)
        self.dept_report_generator.calculate_dept_stats()

        # 生成报告
        report = self.dept_report_generator.format_dept_report(
            dept_stats=None,
            include_details=include_details
        )

        return report

    def run_full_pipeline(
        self,
        input_path: str,
        rules_path: str = None,
        output_report: str = None,
        output_rules: str = None,
        min_support: float = None,
        include_details: bool = False
    ) -> Dict[str, Any]:
        """
        运行完整分析流程

        Args:
            input_path: 输入数据路径
            rules_path: 规则文件路径（如果为 None，从数据中挖掘规则）
            output_report: 报告输出路径（可选）
            output_rules: 规则输出路径（可选）
            min_support: 最小支持度
            include_details: 是否包含详细规则

        Returns:
            Dict: 分析结果摘要
        """
        results = {
            'input_path': input_path,
            'total_records': 0,
            'total_rules': 0,
            'violation_count': 0,
            'violation_rate': 0.0,
            'total_rejection_amount': 0.0,
            'dept_count': 0,
            'report': ''
        }

        try:
            # 1. 加载数据
            self.load_data(input_path)
            results['total_records'] = len(self.records)

            # 2. 挖掘或加载规则
            if rules_path and Path(rules_path).exists():
                # 加载已有规则
                self.load_rules(rules_path)
                # 设置编码映射
                self.rule_engine.set_encoding_map({})
            else:
                # 从数据中挖掘规则
                self.mine_rules(min_support=min_support, output_path=output_rules)
                results['total_rules'] = len(self.rules)

            results['total_rules'] = len(self.rules)

            # 3. 检测违规
            self.detect_violations()

            # 统计
            violations = [r for r in self.matched_records if r.get('has_violation', False)]
            results['violation_count'] = len(violations)
            results['violation_rate'] = len(violations) / len(self.matched_records) if self.matched_records else 0
            results['total_rejection_amount'] = sum(r.get('rejection_amount', 0) for r in violations)

            # 4. 生成报告
            report = self.generate_report(include_details=include_details)
            results['report'] = report

            # 科室统计
            summary = self.dept_report_generator.generate_summary()
            results['dept_count'] = summary['total_depts']

            # 保存报告（可选）
            if output_report:
                with open(output_report, 'w', encoding='utf-8') as f:
                    f.write(report)
                print(f"报告已保存到: {output_report}")

        except Exception as e:
            results['error'] = str(e)
            print(f"错误: {e}")

        return results


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description='医保结算「语法」检测器 - 挖掘和检测高拒付率的诊断+操作组合'
    )

    subparsers = parser.add_subparsers(dest='command', help='子命令')

    # analyze 命令
    analyze_parser = subparsers.add_parser('analyze', help='分析结算数据')
    analyze_parser.add_argument('--input', '-i', required=True, help='输入数据文件（CSV或JSON）')
    analyze_parser.add_argument('--rules', '-r', help='规则文件路径（可选，加载已有规则）')
    analyze_parser.add_argument('--output', '-o', help='报告输出路径')
    analyze_parser.add_argument('--rules-output', help='规则导出路径')
    analyze_parser.add_argument('--min-support', '-s', type=float, default=0.03, help='最小支持度（默认0.03）')
    analyze_parser.add_argument('--min-rejection', '-t', type=float, default=0.3, help='最小拒付率（默认0.3）')
    analyze_parser.add_argument('--details', '-d', action='store_true', help='包含详细规则列表')

    # mine 命令
    mine_parser = subparsers.add_parser('mine', help='挖掘拒付规则')
    mine_parser.add_argument('--input', '-i', required=True, help='输入数据文件')
    mine_parser.add_argument('--output', '-o', required=True, help='规则输出路径')
    mine_parser.add_argument('--min-support', '-s', type=float, default=0.03, help='最小支持度')

    # detect 命令
    detect_parser = subparsers.add_parser('detect', help='检测违规记录')
    detect_parser.add_argument('--input', '-i', required=True, help='输入数据文件')
    detect_parser.add_argument('--rules', '-r', required=True, help='规则文件路径')
    detect_parser.add_argument('--output', '-o', required=True, help='报告输出路径')

    # 解析参数
    args = parser.parse_args()

    if args.command == 'analyze':
        detector = InsuranceGrammarDetector(min_support=args.min_support)
        results = detector.run_full_pipeline(
            input_path=args.input,
            rules_path=args.rules,
            output_report=args.output,
            output_rules=args.rules_output,
            min_support=args.min_support,
            include_details=args.details
        )

        print("\n" + "=" * 60)
        print("分析结果摘要")
        print("=" * 60)
        print(f"记录总数: {results['total_records']}")
        print(f"规则总数: {results['total_rules']}")
        print(f"违规记录数: {results['violation_count']}")
        print(f"违规率: {results['violation_rate']:.1%}")
        print(f"总拒付金额: ¥{results['total_rejection_amount']:,.2f}")
        print(f"涉及科室数: {results['dept_count']}")
        print("=" * 60)

        if 'error' in results:
            print(f"\n错误: {results['error']}")
            sys.exit(1)

    elif args.command == 'mine':
        detector = InsuranceGrammarDetector(min_support=args.min_support)
        detector.load_data(args.input)
        detector.mine_rules(min_support=args.min_support, output_path=args.output)
        print(f"规则已挖掘并保存到: {args.output}")

    elif args.command == 'detect':
        detector = InsuranceGrammarDetector()
        detector.load_data(args.input)
        detector.load_rules(args.rules)
        detector.detect_violations()
        report = detector.generate_report()
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"报告已保存到: {args.output}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()