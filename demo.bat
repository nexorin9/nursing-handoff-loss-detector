@echo off
REM 护理交班信息丢失检测器 - Windows 演示脚本

echo ========================================
echo  护理交班信息丢失检测器 - 演示
echo ========================================
echo.

REM 设置项目根目录
set PROJECT_ROOT=%~dp0

REM 进入项目目录
cd /d %PROJECT_ROOT%

echo [1/3] 运行终端分析（verbose模式）...
python -m src.cli analyze -i data/sample_handoffs.csv --verbose

echo.
echo [2/3] 生成HTML报告...
python -m src.cli report -i data/sample_handoffs.csv -o demo_report.html

echo.
echo [3/3] 导出JSON结果...
python -m src.cli analyze -i data/sample_handoffs.csv --export-json demo_result.json

echo.
echo ========================================
echo  演示完成！
echo ========================================
echo.
echo 生成的文件：
echo   - demo_report.html  (HTML可视化报告)
echo   - demo_result.json  (JSON结构化结果)
echo.
echo 如需查看HTML报告，请在浏览器中打开 demo_report.html
pause