"""
医保结算模拟数据生成器
生成带拒付标记的医保结算模拟数据
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# ICD-10 标准诊断编码（简化版，覆盖主要系统疾病）
DIAGNOSIS_CODES = [
    # 呼吸系统 (J00-J99)
    "J18.900",  # 肺炎
    "J44.151",  # 慢性阻塞性肺疾病急性加重
    "J45.903",  # 支气管哮喘
    "J20.900",  # 急性支气管炎
    "J02.900",  # 急性咽炎
    # 循环系统 (I00-I99)
    "I10.x00",  # 高血压
    "I25.103",  # 冠状动脉粥样硬化性心脏病
    "I50.900",  # 心力衰竭
    "I48.901",  # 心房颤动
    "I63.900",  # 脑梗死
    # 消化系统 (K00-K93)
    "K29.500",  # 慢性胃炎
    "K74.602",  # 肝硬化
    "K80.200",  # 胆囊结石
    "K35.900",  # 急性阑尾炎
    "K56.700",  # 肠梗阻
    # 内分泌/代谢 (E00-E90)
    "E11.900",  # 2型糖尿病
    "E03.900",  # 甲状腺功能减退症
    "E05.900",  # 甲状腺功能亢进症
    # 泌尿系统 (N00-N99)
    "N18.900",  # 慢性肾功能不全
    "N39.000",  # 泌尿系统感染
    # 肌肉骨骼 (M00-M99)
    "M54.500",  # 腰背痛
    "M79.300",  # 滑膜炎
    # 神经系统 (G00-G99)
    "G40.900",  # 癫痫
    "G45.900",  # 短暂性脑缺血发作
    # 血液/免疫 (D50-D89)
    "D69.600",  # 血小板减少症
    # 损伤/中毒 (S00-T98)
    "S72.000",  # 股骨颈骨折
    "T84.400",  # 骨折术后愈合不良
]

# 标准手术/操作编码（简化版）
OPERATION_CODES = [
    # 呼吸系统操作
    "33.410",  # 支气管镜检查
    "96.050",  # 气管插管
    "31.100",  # 气管切开术
    # 循环系统操作
    "36.050",  # 冠状动脉造影
    "36.120",  # 冠脉支架植入
    "37.220",  # 心脏超声检查
    "89.510",  # 心电图
    "88.550",  # 冠脉CT
    # 消化系统操作
    "44.130",  # 胃镜检查
    "45.230",  # 结肠镜检查
    "51.230",  # 腹腔镜胆囊切除术
    "47.010",  # 阑尾切除术（开腹）
    "54.210",  # 腹腔镜手术
    # 内分泌操作
    "06.890",  # 甲状腺部分切除术
    # 泌尿系统操作
    "55.030",  # 经皮肾穿刺
    "56.330",  # 输尿管镜检查
    # 骨科操作
    "79.350",  # 骨折内固定术
    "81.540",  # 膝关节置换术
    "85.120",  # 乳房肿块切除术
    # 神经外科操作
    "01.240",  # 开颅血肿清除术
    # 通用操作
    "89.700",  # 全身体检
    "87.410",  # 腹部CT
    "88.010",  # 头颅CT
    "99.710",  # 输液治疗
    "99.600",  # 输血
]

# 科室编码
DEPT_CODES = [
    "PULM",   # 呼吸内科
    "CARD",   # 心内科
    "GI",     # 消化内科
    "ENDO",   # 内分泌科
    "NEPH",   # 肾内科
    "NEUR",   # 神经内科
    "ORTHO",  # 骨科
    "URO",    # 泌尿外科
    "SURG",   # 普通外科
    "ICU",    # 重症医学科
]

# 高拒付组合（诊断 + 操作 的特定组合会导致高概率拒付）
HIGH_REJECTION_COMBOS = [
    # 肺炎 + 某些高费用操作（易被认定过度医疗）
    (("J18.900",), ("96.050",), 0.75),  # 肺炎 + 气管插管
    (("J18.900",), ("81.540",), 0.80),  # 肺炎 + 膝关节置换
    (("J44.151",), ("36.120",), 0.70),  # COPD + 冠脉支架
    # 糖尿病 + 不相关大手术
    (("E11.900",), ("54.210",), 0.65),  # 糖尿病 + 腹腔镜手术
    (("E11.900",), ("81.540",), 0.70),  # 糖尿病 + 关节置换
    # 高血压 + 非常规操作
    (("I10.x00",), ("54.210",), 0.60),  # 高血压 + 腹腔镜
    (("I10.x00",), ("01.240",), 0.65),  # 高血压 + 开颅手术
    # 心梗 + 某些诊断操作
    (("I63.900",), ("45.230",), 0.55),  # 脑梗死 + 结肠镜
    # 肝硬化 + 大手术
    (("K74.602",), ("51.230",), 0.60),  # 肝硬化 + 胆囊切除
    # 肾衰 + 不合理用药
    (("N18.900",), ("99.600",), 0.50),  # 肾衰 + 输血
]

# 医生编号前缀
DOCTOR_PREFIXES = ["DR", "PR", "FP"]


def generate_doctor_id():
    """生成医生ID"""
    return f"{random.choice(DOCTOR_PREFIXES)}{random.randint(1000, 9999)}"


def generate_patient_id():
    """生成患者ID"""
    return f"PT{random.randint(100000, 999999)}"


def generate_record_id():
    """生成记录ID"""
    return f"R{random.randint(10000000, 99999999)}"


def get_base_rejection_rate():
    """获取基础拒付率"""
    return 0.12  # 12% 基础拒付率


def calculate_rejection(record_diagnosis, record_operations, dept):
    """
    根据诊断和操作组合计算是否拒付
    返回: (is_rejected: bool, reason: str)
    """
    # 检查高拒付组合
    for diag_pattern, op_pattern, rejection_rate in HIGH_REJECTION_COMBOS:
        if record_diagnosis in diag_pattern:
            matching_ops = sum(1 for op in record_operations if op in op_pattern)
            if matching_ops > 0:
                if random.random() < rejection_rate:
                    return True, f"高频拒付组合:{diag_pattern[0]}+{op_pattern[0]}"

    # 基础拒付率
    if random.random() < get_base_rejection_rate():
        return True, "基础违规"

    return False, ""


def generate_patient_records(n=5000, output_path=None):
    """
    生成医保结算模拟数据

    Args:
        n: 生成记录数量
        output_path: 输出CSV路径

    Returns:
        list: 生成的记录列表
    """
    records = []
    start_date = datetime(2025, 1, 1)

    for i in range(n):
        # 随机生成诊断（1-3个）
        num_diagnoses = random.choice([1, 1, 1, 2, 2, 3])
        primary_diagnosis = random.choice(DIAGNOSIS_CODES)
        secondary_diagnoses = random.sample(
            [d for d in DIAGNOSIS_CODES if d != primary_diagnosis],
            min(num_diagnoses - 1, 2)
        )
        all_diagnoses = [primary_diagnosis] + secondary_diagnoses

        # 随机生成操作（0-4个）
        num_operations = random.choice([0, 1, 1, 2, 2, 3, 4])
        operations = random.sample(OPERATION_CODES, min(num_operations, len(OPERATION_CODES)))

        # 随机科室
        dept = random.choice(DEPT_CODES)

        # 随机医生
        doctor = generate_doctor_id()

        # 随机时间
        days_offset = random.randint(0, 120)
        record_date = start_date + timedelta(days=days_offset)

        # 计算费用（基于诊断和操作）
        base_fee = 500
        diagnosis_fee = sum(random.randint(100, 500) for _ in all_diagnoses)
        operation_fee = sum(random.randint(200, 2000) for _ in operations)
        total_fee = base_fee + diagnosis_fee + operation_fee

        # 判断是否拒付
        is_rejected, rejection_reason = calculate_rejection(
            primary_diagnosis, operations, dept
        )

        # 拒付金额
        rejection_amount = total_fee * random.uniform(0.3, 1.0) if is_rejected else 0

        record = {
            "record_id": generate_record_id(),
            "patient_id": generate_patient_id(),
            "primary_diagnosis": primary_diagnosis,
            "secondary_diagnoses": ";".join(secondary_diagnoses) if secondary_diagnoses else "",
            "operations": ";".join(operations) if operations else "",
            "dept_code": dept,
            "doctor_id": doctor,
            "record_date": record_date.strftime("%Y-%m-%d"),
            "total_fee": round(total_fee, 2),
            "rejection_amount": round(rejection_amount, 2) if is_rejected else 0,
            "is_rejected": "是" if is_rejected else "否",
            "rejection_reason": rejection_reason,
        }
        records.append(record)

    # 输出到CSV
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            fieldnames = [
                "record_id", "patient_id", "primary_diagnosis", "secondary_diagnoses",
                "operations", "dept_code", "doctor_id", "record_date", "total_fee",
                "rejection_amount", "is_rejected", "rejection_reason"
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)
        print(f"已生成 {len(records)} 条记录到 {output_path}")

    return records


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='生成模拟医保结算数据')
    parser.add_argument('--output', default='data/insurance_records.csv', help='输出文件路径')
    parser.add_argument('--count', type=int, default=5000, help='生成记录数量')
    args = parser.parse_args()

    records = generate_patient_records(n=args.count, output_path=args.output)

    # 统计信息
    total = len(records)
    rejected = sum(1 for r in records if r["is_rejected"] == "是")
    print(f"\n=== 数据统计 ===")
    print(f"总记录数: {total}")
    print(f"拒付记录数: {rejected}")
    print(f"拒付率: {rejected/total*100:.2f}%")