"""
配置验证器
验证配置文件的格式和参数合法性
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional


class ConfigValidator:
    """配置验证器"""

    def __init__(self):
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def validate_thresholds(self, config: Dict[str, Any]) -> bool:
        """验证阈值配置"""
        if 'min_support' in config:
            min_support = config['min_support']
            if not isinstance(min_support, (int, float)):
                self.errors.append("min_support must be a number")
            elif min_support < 0 or min_support > 1:
                self.errors.append("min_support must be between 0 and 1")

        if 'min_rejection_rate' in config:
            min_rejection = config['min_rejection_rate']
            if not isinstance(min_rejection, (int, float)):
                self.errors.append("min_rejection_rate must be a number")
            elif min_rejection < 0 or min_rejection > 1:
                self.errors.append("min_rejection_rate must be between 0 and 1")

        if 'min_sample_count' in config:
            min_samples = config['min_sample_count']
            if not isinstance(min_samples, int):
                self.errors.append("min_sample_count must be an integer")
            elif min_samples < 1:
                self.errors.append("min_sample_count must be at least 1")

        return len(self.errors) == 0

    def validate_data_format(self, data: List[Dict[str, Any]]) -> bool:
        """验证数据格式"""
        if not data:
            self.errors.append("Data is empty")
            return False

        required_fields = ['record_id', 'primary_diagnosis', 'dept_code']
        first_record = data[0]

        for field in required_fields:
            if field not in first_record:
                self.errors.append(f"Missing required field: {field}")

        return len(self.errors) == 0

    def validate_rule_format(self, rule: Dict[str, Any]) -> bool:
        """验证规则格式"""
        required_fields = ['itemset', 'support', 'rejection_rate', 'total_count']
        for field in required_fields:
            if field not in rule:
                self.errors.append(f"Missing required field in rule: {field}")

        if 'itemset' in rule and not isinstance(rule['itemset'], list):
            self.errors.append("itemset must be a list")

        return len(self.errors) == 0

    def validate_config_file(self, config_path: str) -> bool:
        """验证配置文件"""
        path = Path(config_path)

        if not path.exists():
            self.errors.append(f"Config file not found: {config_path}")
            return False

        try:
            with open(path, 'r', encoding='utf-8') as f:
                config = json.load(f)
        except json.JSONDecodeError as e:
            self.errors.append(f"Invalid JSON: {e}")
            return False

        return self.validate_thresholds(config)

    def print_validation_errors(self) -> str:
        """打印验证错误"""
        if not self.errors:
            return ""

        lines = ["验证错误:"]
        for i, error in enumerate(self.errors, 1):
            lines.append(f"  {i}. {error}")

        return "\n".join(lines)


def validate_config(config_path: str) -> bool:
    """验证配置文件（便捷函数）"""
    validator = ConfigValidator()
    return validator.validate_config_file(config_path)