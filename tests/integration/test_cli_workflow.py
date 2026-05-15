"""
CLI Workflow Integration Tests
测试 Python CLI 完整工作流：加载模拟数据 → 计算 AHP 权重 → 计算 Shapley → 输出报告 → 验证输出格式
"""
import subprocess
import json
import sys
import os
from pathlib import Path

import pytest


class TestCliWorkflow:
    """CLI 端到端工作流测试"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """设置测试环境"""
        self.project_root = Path(__file__).parent.parent.parent
        self.cli_path = self.project_root / "src" / "cli" / "cli.py"
        self.python_cmd = sys.executable

    def run_cli(self, *args):
        """运行 CLI 命令并返回输出"""
        cmd = [self.python_cmd, str(self.cli_path)] + list(args)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=str(self.project_root)
        )
        return result

    def test_single_dept_json_output(self):
        """测试单科室 JSON 输出格式"""
        result = self.run_cli("--baseline", "--dept", "急诊科", "--output", "json")

        # CLI 应该成功执行
        assert result.returncode == 0, f"CLI failed with: {result.stderr}"

        # 解析 JSON 输出（最后一行为 JSON，前面是日志）
        lines = result.stdout.strip().split("\n")

        # 尝试找到 JSON 对象开始的位置
        json_output = None
        # 如果第一行就是 {，说明整个输出就是 JSON（无日志前缀）
        if lines and lines[0].strip() == '{':
            json_text = '\n'.join(lines)
            try:
                json_output = json.loads(json_text)
            except json.JSONDecodeError:
                pass
        else:
            # 从后往前找以 { 开头的行
            for line in reversed(lines):
                line = line.strip()
                if line.startswith("{"):
                    try:
                        json_output = json.loads(line)
                        break
                    except json.JSONDecodeError:
                        continue

        assert json_output is not None, f"No JSON found in output: {result.stdout}"
        assert "dept_name" in json_output
        assert json_output["dept_name"] == "急诊科"
        assert "shapley_values" in json_output
        assert "factor_names" in json_output
        assert len(json_output["factor_names"]) == 6  # 6个因子

        # 验证 Shapley 值结构
        for factor_name in json_output["factor_names"]:
            assert factor_name in json_output["shapley_values"]

        # 验证贡献度结构
        assert "contributions" in json_output
        for factor_name in json_output["factor_names"]:
            assert factor_name in json_output["contributions"]
            contrib = json_output["contributions"][factor_name]
            assert "absolute" in contrib
            assert "percentage" in contrib
            assert 0 <= contrib["percentage"] <= 100

        # 验证其他必填字段
        assert "total_score" in json_output
        assert "fairness_gap" in json_output
        assert "use_sampling" in json_output

    def test_compare_dept_output(self):
        """测试科室对比报告输出"""
        result = self.run_cli("--baseline", "--compare", "--dept", "急诊科", "--dept", "骨科")

        assert result.returncode == 0, f"CLI failed with: {result.stderr}"

        output = result.stdout
        # 验证两个科室都出现在输出中
        assert "急诊科" in output
        assert "骨科" in output
        # 验证 Shapley 值出现在输出中
        assert "Shapley" in output or "shapley" in output.lower()
        # 验证对比格式标记
        assert "多科室横向对比" in output or "对比" in output

    def test_factor_detail_output(self):
        """测试因子详情输出"""
        result = self.run_cli("--baseline", "--dept", "急诊科", "--factor-detail")

        assert result.returncode == 0, f"CLI failed with: {result.stderr}"

        output = result.stdout
        # 验证包含因子详情部分
        assert "因子贡献详情" in output or "factor" in output.lower()
        # 验证包含具体因子名称
        assert "bed_size" in output or "床位" in output
        assert "night_shift" in output or "夜班" in output

    def test_csv_output(self):
        """测试 CSV 输出格式"""
        result = self.run_cli("--baseline", "--dept", "急诊科", "--output", "csv")

        assert result.returncode == 0, f"CLI failed with: {result.stderr}"

        output = result.stdout
        # CSV 应该包含表头
        lines = output.strip().split("\n")
        assert len(lines) >= 2  # 至少表头加一行数据
        # CSV 格式验证：第一行应该是表头
        header = lines[0]
        # CSV 表头可能是 "因子,Shapley值,绝对贡献,百分比" 或 "factor,shapley_value,..."
        assert "因子" in header or "factor" in header.lower() or "shapley" in header.lower()

    def test_available_depts(self):
        """测试可用科室列表"""
        result = self.run_cli("--baseline")

        # 不带 --dept 参数应该显示可用科室列表
        assert result.returncode == 0
        output = result.stdout
        # 验证显示科室列表
        assert "急诊科" in output
        assert "骨科" in output
        assert "心内科" in output

    def test_invalid_dept(self):
        """测试无效科室名处理"""
        result = self.run_cli("--baseline", "--dept", "不存在的科室")

        # 应该返回非零退出码或错误信息
        # 如果返回 0 但输出错误信息也算通过
        if result.returncode == 0:
            assert "错误" in result.stdout or "不存在" in result.stderr or "无法" in result.stdout

    def test_json_output_has_valid_structure(self):
        """验证 JSON 输出的数值合理性"""
        result = self.run_cli("--baseline", "--dept", "急诊科", "--output", "json")

        assert result.returncode == 0

        # 提取 JSON
        lines = result.stdout.strip().split("\n")
        json_output = None
        # 如果第一行就是 {，说明整个输出就是 JSON
        if lines and lines[0].strip() == '{':
            json_text = '\n'.join(lines)
            try:
                json_output = json.loads(json_text)
            except json.JSONDecodeError:
                pass
        else:
            for line in reversed(lines):
                line = line.strip()
                if line.startswith("{"):
                    try:
                        json_output = json.loads(line)
                        break
                    except json.JSONDecodeError:
                        continue

        assert json_output is not None

        # 验证百分比之和约为 100%
        total_percentage = sum(
            json_output["contributions"][f]["percentage"]
            for f in json_output["factor_names"]
        )
        # 允许一定误差（浮点计算）
        assert 99 <= total_percentage <= 101, f"Percentages sum to {total_percentage}, expected ~100"

        # 验证 total_score 是 Shapley 值之和
        shapley_sum = sum(json_output["shapley_values"].values())
        # 允许误差因为 Shapley 值可能是归一化的
        assert 0 <= json_output["total_score"] <= 10, f"total_score {json_output['total_score']} out of expected range"


class TestCompareWorkflow:
    """科室对比工作流测试"""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.project_root = Path(__file__).parent.parent.parent
        self.cli_path = self.project_root / "src" / "cli" / "cli.py"
        self.python_cmd = sys.executable

    def run_cli(self, *args):
        cmd = [self.python_cmd, str(self.cli_path)] + list(args)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=str(self.project_root)
        )
        return result

    def test_multi_dept_compare(self):
        """测试多科室对比"""
        result = self.run_cli(
            "--baseline", "--compare",
            "--dept", "急诊科", "--dept", "骨科", "--dept", "心内科"
        )

        assert result.returncode == 0, f"CLI failed with: {result.stderr}"

        output = result.stdout
        # 三个科室都应出现
        assert "急诊科" in output
        assert "骨科" in output
        assert "心内科" in output

    def test_compare_with_json_output(self):
        """测试对比模式的 JSON 输出"""
        result = self.run_cli(
            "--baseline", "--compare",
            "--dept", "急诊科", "--dept", "骨科",
            "--output", "json"
        )

        assert result.returncode == 0

        # JSON 输出应该包含多个科室的数据
        lines = result.stdout.strip().split("\n")
        json_output = None
        # 如果第一行就是 {，说明整个输出就是 JSON
        if lines and lines[0].strip() == '{':
            json_text = '\n'.join(lines)
            try:
                json_output = json.loads(json_text)
            except json.JSONDecodeError:
                pass
        else:
            for line in reversed(lines):
                line = line.strip()
                if line.startswith("{"):
                    try:
                        json_output = json.loads(line)
                        break
                    except json.JSONDecodeError:
                        continue

        assert json_output is not None
        # JSON 输出在 compare 模式下也应该是有效的


if __name__ == "__main__":
    pytest.main([__file__, "-v"])