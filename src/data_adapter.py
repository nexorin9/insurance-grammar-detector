"""
数据适配层
支持 CSV/JSON 格式的医保结算数据读取
"""

import csv
import json
from pathlib import Path
from typing import Dict, List, Optional, Any


class DataAdapter:
    """医保结算数据适配器"""

    REQUIRED_FIELDS = [
        "record_id",
        "patient_id",
        "primary_diagnosis",
        "dept_code",
        "record_date",
        "total_fee",
        "is_rejected",
    ]

    OPTIONAL_FIELDS = [
        "secondary_diagnoses",
        "operations",
        "doctor_id",
        "rejection_amount",
        "rejection_reason",
    ]

    def __init__(self):
        self.records: List[Dict[str, Any]] = []
        self.source_path: Optional[str] = None
        self.source_format: Optional[str] = None

    def load_csv(self, path: str) -> List[Dict[str, Any]]:
        """
        从 CSV 文件加载结算数据

        Args:
            path: CSV 文件路径

        Returns:
            List[Dict]: 结算记录列表
        """
        self.source_path = path
        self.source_format = "csv"
        self.records = []

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 转换数值字段
                if "total_fee" in row:
                    row["total_fee"] = float(row["total_fee"]) if row["total_fee"] else 0.0
                if "rejection_amount" in row:
                    row["rejection_amount"] = float(row["rejection_amount"]) if row["rejection_amount"] else 0.0
                self.records.append(row)

        return self.records

    def load_json(self, path: str) -> List[Dict[str, Any]]:
        """
        从 JSON 文件加载结算数据

        Args:
            path: JSON 文件路径

        Returns:
            List[Dict]: 结算记录列表
        """
        self.source_path = path
        self.source_format = "json"
        self.records = []

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                self.records = data
            elif isinstance(data, dict) and "records" in data:
                self.records = data["records"]

        return self.records

    def validate_records(self) -> tuple[bool, List[str]]:
        """
        验证记录是否包含必填字段

        Returns:
            tuple: (是否通过验证, 错误信息列表)
        """
        errors = []

        if not self.records:
            errors.append("记录列表为空")
            return False, errors

        for idx, record in enumerate(self.records):
            missing_fields = []
            for field in self.REQUIRED_FIELDS:
                if field not in record or not record[field]:
                    missing_fields.append(field)

            if missing_fields:
                record_id = record.get("record_id", f"索引{idx}")
                errors.append(f"记录 {record_id} 缺少必填字段: {', '.join(missing_fields)}")

        # 检查字段类型
        for idx, record in enumerate(self.records):
            record_id = record.get("record_id", f"索引{idx}")

            if "total_fee" in record:
                try:
                    fee = float(record["total_fee"])
                    if fee < 0:
                        errors.append(f"记录 {record_id} 的 total_fee 不能为负数")
                except (ValueError, TypeError):
                    errors.append(f"记录 {record_id} 的 total_fee 格式错误")

        return len(errors) == 0, errors

    def get_record_count(self) -> int:
        """获取记录数量"""
        return len(self.records)

    def get_records(self) -> List[Dict[str, Any]]:
        """获取所有记录"""
        return self.records

    def filter_by_dept(self, dept_code: str) -> List[Dict[str, Any]]:
        """按科室筛选记录"""
        return [r for r in self.records if r.get("dept_code") == dept_code]

    def filter_rejected(self) -> List[Dict[str, Any]]:
        """筛选拒付记录"""
        return [r for r in self.records if r.get("is_rejected") == "是"]

    def get_dept_codes(self) -> List[str]:
        """获取所有科室编码"""
        return list(set(r.get("dept_code", "") for r in self.records if r.get("dept_code")))

    def get_diagnosis_codes(self) -> List[str]:
        """获取所有诊断编码"""
        codes = set()
        for r in self.records:
            if r.get("primary_diagnosis"):
                codes.add(r["primary_diagnosis"])
            if r.get("secondary_diagnoses"):
                for code in r["secondary_diagnoses"].split(";"):
                    if code:
                        codes.add(code)
        return sorted(codes)

    def get_operation_codes(self) -> List[str]:
        """获取所有操作编码"""
        codes = set()
        for r in self.records:
            if r.get("operations"):
                for code in r["operations"].split(";"):
                    if code:
                        codes.add(code)
        return sorted(codes)

    def summary(self) -> Dict[str, Any]:
        """获取数据摘要"""
        total = len(self.records)
        rejected = len(self.filter_rejected())

        return {
            "total_records": total,
            "rejected_records": rejected,
            "rejection_rate": rejected / total if total > 0 else 0,
            "dept_count": len(self.get_dept_codes()),
            "diagnosis_count": len(self.get_diagnosis_codes()),
            "operation_count": len(self.get_operation_codes()),
            "source_path": self.source_path,
            "source_format": self.source_format,
        }


if __name__ == "__main__":
    # 测试数据适配器
    adapter = DataAdapter()

    # 尝试加载 CSV 数据
    csv_path = "data/insurance_records.csv"
    if Path(csv_path).exists():
        records = adapter.load_csv(csv_path)
        print(f"已加载 {len(records)} 条记录")

        is_valid, errors = adapter.validate_records()
        if is_valid:
            print("数据验证通过")
        else:
            print("数据验证失败:")
            for err in errors:
                print(f"  - {err}")

        summary = adapter.summary()
        print(f"\n=== 数据摘要 ===")
        for key, value in summary.items():
            print(f"{key}: {value}")
    else:
        print(f"测试数据文件不存在: {csv_path}")