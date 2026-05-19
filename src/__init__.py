"""
insurance_grammar_detector - 医保结算「语法」检测器
"""

__version__ = '1.0.0'
__author__ = 'Insurance Grammar Detector Team'

# 导出主要类
from .data_adapter import DataAdapter
from .transaction_builder import TransactionBuilder
from .fp_growth_engine import FPGrowthEngine
from .rejection_rule_generator import RejectionRuleGenerator
from .rule_engine import RuleEngine
from .dept_report_generator import DeptReportGenerator

__all__ = [
    'DataAdapter',
    'TransactionBuilder',
    'FPGrowthEngine',
    'RejectionRuleGenerator',
    'RuleEngine',
    'DeptReportGenerator',
]