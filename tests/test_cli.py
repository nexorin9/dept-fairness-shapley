"""CLI 集成测试"""
import pytest
import sys
import os
import json
import subprocess

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.cli.cli import (
    load_data,
    compute_shapley,
    format_text_report,
    format_json_report,
    format_csv_report,
    compare_depts
)
from src.engine.data_adapter import simulate_sample_data, DeptDataRecord


class TestCliDataLoading:
    """测试数据加载功能"""

    def test_load_data_with_baseline(self):
        """测试使用模拟数据加载"""
        records = load_data(use_baseline=True)
        assert len(records) == 10
        assert all(isinstance(r, DeptDataRecord) for r in records)

    def test_simulate_sample_data(self):
        """测试模拟数据生成"""
        records = simulate_sample_data()
        assert len(records) == 10

        dept_names = [r.dept_name for r in records]
        assert "急诊科" in dept_names
        assert "骨科" in dept_names


class TestShapleyComputation:
    """测试 Shapley 值计算"""

    def test_compute_shapley_single_dept(self):
        """测试单个科室 Shapley 值计算"""
        records = simulate_sample_data()
        result = compute_shapley("急诊科", records)

        assert "dept_name" in result
        assert "shapley_values" in result
        assert "contributions" in result
        assert result["dept_name"] == "急诊科"
        assert len(result["shapley_values"]) == 6

    def test_compute_shapley_invalid_dept(self):
        """测试无效科室"""
        records = simulate_sample_data()
        result = compute_shapley("不存在的科室", records)

        assert "error" in result

    def test_compare_depts(self):
        """测试多科室对比"""
        records = simulate_sample_data()
        result = compare_depts(["急诊科", "骨科"], records)

        assert result["type"] == "compare"
        assert len(result["results"]) == 2
        assert "急诊科" in result["results"]
        assert "骨科" in result["results"]


class TestReportFormatting:
    """测试报告格式化"""

    def test_format_text_report(self):
        """测试纯文本报告格式"""
        records = simulate_sample_data()
        result = compute_shapley("急诊科", records)

        report = format_text_report(result)
        assert "急诊科" in report
        assert "Shapley 值" in report
        assert "综合评分" in report

    def test_format_json_report(self):
        """测试 JSON 报告格式"""
        records = simulate_sample_data()
        result = compute_shapley("急诊科", records)

        json_str = format_json_report(result)
        parsed = json.loads(json_str)

        assert parsed["dept_name"] == "急诊科"
        assert "shapley_values" in parsed

    def test_format_csv_report(self):
        """测试 CSV 报告格式"""
        records = simulate_sample_data()
        result = compute_shapley("急诊科", records)

        csv_str = format_csv_report(result)
        lines = csv_str.split("\n")

        assert lines[0] == "因子,Shapley值,绝对贡献,百分比"
        assert any("bed_size" in line for line in lines[1:])


class TestCliIntegration:
    """测试 CLI 端到端运行"""

    @property
    def project_root(self):
        """获取项目根目录（dept-fairness-shapley/）"""
        # 从 tests/test_cli.py -> tests/ -> 项目根目录
        return os.path.join(os.path.dirname(__file__), '..')

    def test_cli_help(self):
        """测试 CLI 帮助信息"""
        result = subprocess.run(
            ["python", "src/cli/cli.py", "--help"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=self.project_root
        )
        assert result.returncode == 0
        assert "科室绩效公平感" in result.stdout

    def test_cli_dept_list(self):
        """测试科室列表"""
        result = subprocess.run(
            ["python", "src/cli/cli.py", "--baseline"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=self.project_root
        )
        assert "可用科室" in result.stdout

    def test_cli_single_dept_text(self):
        """测试单个科室文本输出"""
        result = subprocess.run(
            ["python", "src/cli/cli.py", "--dept", "急诊科", "--baseline", "--output", "text"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=self.project_root
        )
        assert result.returncode == 0
        assert "急诊科" in result.stdout

    def test_cli_single_dept_json(self):
        """测试单个科室 JSON 输出"""
        result = subprocess.run(
            ["python", "src/cli/cli.py", "--dept", "急诊科", "--baseline", "--output", "json"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=self.project_root
        )
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["dept_name"] == "急诊科"

    def test_cli_compare(self):
        """测试多科室对比"""
        result = subprocess.run(
            ["python", "src/cli/cli.py", "--dept", "急诊科", "--dept", "骨科", "--baseline", "--compare"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=self.project_root
        )
        assert result.returncode == 0
        assert "急诊科" in result.stdout
        assert "骨科" in result.stdout

    def test_cli_factor_detail(self):
        """测试因子详情输出"""
        result = subprocess.run(
            ["python", "src/cli/cli.py", "--dept", "急诊科", "--baseline", "--factor-detail"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=self.project_root
        )
        assert result.returncode == 0
        assert "因子贡献详情" in result.stdout

    def test_cli_radar_chart(self):
        """测试雷达图输出"""
        result = subprocess.run(
            ["python", "src/cli/cli.py", "--dept", "急诊科", "--baseline", "--radar"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=self.project_root
        )
        assert result.returncode == 0
        # 雷达图输出包含 ASCII 字符
        assert "雷达图" in result.stdout or "床位" in result.stdout


if __name__ == "__main__":
    pytest.main([__file__, "-v"])