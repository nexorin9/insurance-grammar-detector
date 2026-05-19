# 使用文档

## 简介

医保结算「语法」检测器（Insurance Grammar Detector）是一个用于挖掘和检测医保结算中高频拒付模式的数据分析工具。通过FP-Growth频繁项集挖掘算法，自动发现诊断+操作组合中的高拒付率规则。

## 环境要求

### Python 环境
- Python 3.8 或更高版本
- 依赖包（见 requirements.txt）:
  - pandas >= 1.5
  - mlxtend >= 0.21
  - numpy >= 1.24

### Node.js 环境（可选，用于CLI）
- Node.js 16 或更高版本
- 依赖包（见 package.json）:
  - commander >= 12
  - chalk >= 5
  - ora >= 8

## 安装

```bash
# 安装Python依赖
pip install -r requirements.txt

# 安装Node.js依赖（可选）
npm install
```

## 数据格式

### 输入数据（CSV格式）

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| record_id | string | 是 | 记录唯一标识 |
| patient_id | string | 是 | 患者ID |
| primary_diagnosis | string | 是 | 主诊断编码（ICD-10） |
| secondary_diagnoses | string | 否 | 次要诊断编码（分号分隔） |
| operations | string | 否 | 操作编码（分号分隔） |
| dept_code | string | 是 | 科室代码 |
| doctor_id | string | 是 | 医生ID |
| record_date | string | 是 | 记录日期（YYYY-MM-DD） |
| total_fee | float | 是 | 总费用 |
| rejection_amount | float | 否 | 拒付金额 |
| is_rejected | string | 否 | 是否拒付（是/否） |
| rejection_reason | string | 否 | 拒付原因 |

### 示例数据

```csv
record_id,patient_id,primary_diagnosis,secondary_diagnoses,operations,dept_code,doctor_id,record_date,total_fee,rejection_amount,is_rejected,rejection_reason
R0000001,PT100001,I10.x00,,36.120,CARD,DR1001,2025-01-15,8500.00,5000.00,是,高频拒付组合:I10.x00+36.120
R0000002,PT100002,J18.900,,96.050,PULM,DR2001,2025-01-16,12000.00,9500.00,是,高频拒付组合:J18.900+96.050
```

## 命令参考

### Python CLI

```bash
# 分析数据（自动挖掘规则）
python src/main.py analyze --input data/insurance_records.csv

# 使用已有规则分析
python src/main.py analyze --input data/insurance_records.csv --rules data/rules.json

# 挖掘规则
python src/main.py mine --input data/insurance_records.csv --output data/rules.json

# 检测违规
python src/main.py detect --input data/insurance_records.csv --rules data/rules.json --output report.txt
```

### Node.js CLI

```bash
# 分析数据
node bin/cli.js analyze -i data/insurance_records.csv

# 生成模拟数据
node bin/cli.js generate-data -c 5000 -o data/insurance_records.csv

# 列出规则
node bin/cli.js list-rules -r data/rules.json

# 导出规则
node bin/cli.js export-rules -r data/rules.json -f csv
```

## 命令行参数

### analyze 命令

| 参数 | 简写 | 默认值 | 说明 |
|------|------|--------|------|
| --input | -i | data/insurance_records.csv | 输入数据文件 |
| --rules | -r | （自动挖掘） | 规则文件路径 |
| --output | -o | （输出到屏幕） | 报告输出路径 |
| --rules-output | - | （不导出） | 规则导出路径 |
| --min-support | -s | 0.03 | 最小支持度 |
| --min-rejection | -t | 0.3 | 最小拒付率 |
| --details | -d | false | 包含详细规则列表 |
| --format | -f | text | 输出格式（text/html） |

### generate-data 命令

| 参数 | 简写 | 默认值 | 说明 |
|------|------|--------|------|
| --count | -c | 5000 | 生成记录数量 |
| --output | -o | data/insurance_records.csv | 输出文件路径 |

### list-rules 命令

| 参数 | 简写 | 默认值 | 说明 |
|------|------|--------|------|
| --rules | -r | data/rules.json | 规则文件路径 |
| --format | -f | table | 输出格式（json/table） |
| --limit | -l | 20 | 显示条数限制 |

## 输出解读

### 科室报告

```
============================================================
科室级「语法错误」报告
============================================================

【汇总统计】
  科室总数: 10
  记录总数: 5000
  违规记录数: 856
  总拒付金额: ¥4,256,800.00
  整体违规率: 17.1%

【科室排名】（按违规数降序）
------------------------------------------------------------
科室代码         违规数     违规率       拒付金额     风险等级
------------------------------------------------------------
CARD              156      23.5%    ¥890,000.00      🔴高危
PULM              134      21.2%    ¥720,000.00      🔴高危
ORTHO              98      18.5%    ¥580,000.00      🟡中危
...
```

### 规则列表

规则按拒付率降序排列，显示：
- 诊断编码 + 操作编码
- 支持度（该组合在数据中的出现频率）
- 拒付率（该组合被拒付的比例）
- 样本数（该组合的总记录数）

## 风险等级说明

| 等级 | 标识 | 拒付率范围 | 说明 |
|------|------|-----------|------|
| HIGH | 🔴 | >= 60% | 高风险，需重点关注 |
| MEDIUM | 🟡 | 40-60% | 中风险，建议核查 |
| LOW | 🟢 | < 40% | 低风险，常规监控 |

## 常见问题

### Q: 为什么某些高拒付组合没有被挖掘出来？

A: 可能原因：
1. 支持度过低：该组合在数据中出现次数太少
2. 最小支持度设置过高：尝试降低 `--min-support`
3. 样本数量不足：需要更多数据来发现统计显著的模式

### Q: 如何处理误报？

A: 可以通过以下方式减少误报：
1. 调高最小拒付率阈值（`--min-rejection`）
2. 增加最小样本数要求（`min_sample_count`）
3. 在规则生成后人工审核过滤

### Q: 导出的规则可以手动修改吗？

A: 可以。规则文件是JSON格式，可以手动编辑。但建议在理解规则含义的前提下进行修改。

## 算法说明

本工具使用FP-Growth（频繁模式增长）算法挖掘频繁项集，然后计算每个项集的条件拒付率，筛选高拒付率规则。

详见 [docs/algorithm.md](algorithm.md)。

## 性能指标

- 5000条记录处理时间：< 10秒
- 10000条记录处理时间：< 30秒
- 内存占用：约500MB（5000条记录）

## 联系方式

如有问题或建议，请联系作者。