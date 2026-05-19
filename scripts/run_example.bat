@echo off
REM 医保结算「语法」检测器 - 示例运行脚本
REM 一键运行完整示例流程

echo ============================================================
echo 医保结算「语法」检测器 - 示例运行
echo ============================================================
echo.

REM 设置工作目录
cd /d "%~dp0.."

REM 开始计时
set START_TIME=%TIME%

REM 步骤1: 生成模拟数据
echo [1/4] 生成模拟数据（5000条）...
python -c "from src.data_simulator import generate_patient_records; generate_patient_records(5000, 'data/insurance_records.csv')"
if %ERRORLEVEL% neq 0 (
    echo 生成数据失败!
    exit /b 1
)
echo.

REM 步骤2: 验证数据
echo [2/4] 验证数据质量...
python scripts/validate_data.py data/insurance_records.csv
echo.

REM 步骤3: 执行分析
echo [3/4] 执行规则挖掘和违规检测...
python src/main.py analyze --input data/insurance_records.csv --output data/report.txt --rules-output data/rules.json
echo.

REM 步骤4: 显示报告摘要
echo [4/4] 分析完成！
echo.
echo 报告已保存到: data/report.txt
echo 规则已保存到: data/rules.json
echo.

REM 结束计时
set END_TIME=%TIME%

echo ============================================================
echo 执行完成
echo 开始时间: %START_TIME%
echo 结束时间: %END_TIME%
echo ============================================================

pause