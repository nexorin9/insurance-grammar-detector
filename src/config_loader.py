"""
JSON配置加载器
统一加载和管理所有JSON配置文件
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigLoader:
    """配置加载器"""

    def __init__(self, config_dir: str = None):
        if config_dir:
            self.config_dir = Path(config_dir)
        else:
            self.config_dir = Path(__file__).parent.parent / 'config'

        self._thresholds = None
        self._icd_mapping = None
        self._mock_config = None

    def load_thresholds(self) -> Dict[str, Any]:
        """加载规则阈值配置"""
        if self._thresholds is None:
            thresholds_path = self.config_dir / 'rule_thresholds.json'
            if thresholds_path.exists():
                with open(thresholds_path, 'r', encoding='utf-8') as f:
                    self._thresholds = json.load(f)
            else:
                self._thresholds = {}

        return self._thresholds

    def load_icd_mapping(self) -> Dict[str, Any]:
        """加载ICD编码映射表"""
        if self._icd_mapping is None:
            icd_path = Path(__file__).parent.parent / 'data' / 'icd_mapping.json'
            if icd_path.exists():
                with open(icd_path, 'r', encoding='utf-8') as f:
                    self._icd_mapping = json.load(f)
            else:
                self._icd_mapping = {}

        return self._icd_mapping

    def load_mock_config(self) -> Dict[str, Any]:
        """加载模拟数据生成配置"""
        if self._mock_config is None:
            mock_path = self.config_dir / 'mock_config.json'
            if mock_path.exists():
                with open(mock_path, 'r', encoding='utf-8') as f:
                    self._mock_config = json.load(f)
            else:
                self._mock_config = {}

        return self._mock_config

    def load_json(self, file_path: str) -> Dict[str, Any]:
        """通用JSON加载方法"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {file_path}")

        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def reload_config(self, config_name: str) -> None:
        """热重载配置"""
        if config_name == 'thresholds':
            self._thresholds = None
            self.load_thresholds()
        elif config_name == 'icd_mapping':
            self._icd_mapping = None
            self.load_icd_mapping()
        elif config_name == 'mock_config':
            self._mock_config = None
            self.load_mock_config()


def get_config_loader(config_dir: str = None) -> ConfigLoader:
    """获取配置加载器实例"""
    return ConfigLoader(config_dir)