"""
TypeScript CLI and Python CLI Pipeline Integration Tests
测试 Python CLI 输出到 TypeScript CLI 的完整管道：Python JSON → TypeScript 解析 → 彩色雷达图渲染
"""
import subprocess
import json
import sys
import os
from pathlib import Path

import pytest


class TestPipeline:
    """Python + TypeScript CLI 联合测试"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """设置测试环境"""
        self.project_root = Path(__file__).parent.parent.parent
        self.cli_path = self.project_root / "src" / "cli" / "cli.py"
        self.node_path = "node"
        self.node_app_dist = self.project_root / "node_app" / "dist" / "index.js"
        self.python_cmd = sys.executable

    def run_python_cli(self, *args):
        """运行 Python CLI 命令并返回输出"""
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

    def run_pipeline(self, *python_args):
        """运行 Python CLI 并通过管道传给 Node CLI"""
        python_cmd = [self.python_cmd, str(self.cli_path)] + list(python_args)

        # 判断是否使用 compare 命令
        use_compare = "--compare" in python_args

        # 根据是否 compare 决定使用哪个 Node 命令
        node_cmd = [self.node_path, str(self.node_app_dist), "compare" if use_compare else "report"]

        # 运行 Python CLI
        python_proc = subprocess.run(
            python_cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=str(self.project_root)
        )

        if python_proc.returncode != 0:
            return type('obj', (object,), {'returncode': python_proc.returncode, 'stderr': python_proc.stderr, 'stdout': ''})()

        # 提取 JSON（跳过日志行）
        lines = python_proc.stdout.strip().split("\n")
        json_lines = []
        found_json = False
        for line in lines:
            if line.strip() == '{':
                found_json = True
            if found_json:
                json_lines.append(line)

        json_str = "\n".join(json_lines)

        # 运行 Node CLI，传入 JSON
        node_proc = subprocess.run(
            node_cmd,
            input=json_str,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=str(self.project_root)
        )
        return type('obj', (object,), {'returncode': node_proc.returncode, 'stdout': node_proc.stdout, 'stderr': node_proc.stderr})()

    def test_pipeline_single_dept_radar_chart(self):
        """测试：单科室雷达图渲染"""
        result = self.run_pipeline("--baseline", "--dept", "急诊科", "--output", "json")
        
        assert result.returncode == 0, f"Pipeline failed: {result.stderr}"
        assert "急诊科" in result.stdout, "科室名未出现在输出中"
        assert "Shapley" in result.stdout or "shapley" in result.stdout.lower(), "Shapley 值未出现在输出中"
        assert "▓" in result.stdout or "*" in result.stdout or "█" in result.stdout, "雷达图未正确渲染"

    def test_pipeline_compare_dept_bar_chart(self):
        """测试：多科室对比条形图渲染"""
        result = self.run_pipeline("--baseline", "--compare", "--dept", "急诊科", "--dept", "骨科", "--output", "json")
        
        assert result.returncode == 0, f"Pipeline failed: {result.stderr}"
        assert "急诊科" in result.stdout, "急诊科未出现在输出中"
        assert "骨科" in result.stdout, "骨科未出现在输出中"
        assert "vs" in result.stdout or "对比" in result.stdout, "对比报告格式不正确"

    def test_pipeline_json_structure_preserved(self):
        """测试：JSON 结构在管道中正确保留"""
        result = self.run_pipeline("--baseline", "--dept", "急诊科", "--output", "json")
        
        assert result.returncode == 0, f"Pipeline failed: {result.stderr}"
        # 输出应该包含科室信息和 Shapley 值标签
        assert "急诊科" in result.stdout
        # 应该渲染了某种图表元素（条形图、雷达图等）
        assert "█" in result.stdout or "▓" in result.stdout or "░" in result.stdout, "图表未正确渲染"

    def test_compare_pipeline_with_compare_command(self):
        """测试：compare 命令的管道传输"""
        python_cmd = [self.python_cmd, str(self.cli_path), "--baseline", "--compare", 
                      "--dept", "急诊科", "--dept", "骨科", "--output", "json"]
        
        python_proc = subprocess.run(
            python_cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=str(self.project_root)
        )
        
        assert python_proc.returncode == 0, f"Python CLI failed: {python_proc.stderr}"
        
        # 提取 JSON
        lines = python_proc.stdout.strip().split("\n")
        json_lines = []
        found_json = False
        for line in lines:
            if line.strip() == '{':
                found_json = True
            if found_json:
                json_lines.append(line)
        json_str = "\n".join(json_lines)
        
        # 传给 Node CLI compare 命令
        node_cmd = [self.node_path, str(self.node_app_dist), "compare"]
        node_proc = subprocess.run(
            node_cmd,
            input=json_str,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=str(self.project_root)
        )
        
        assert node_proc.returncode == 0, f"Node CLI compare failed: {node_proc.stderr}"
        assert "急诊科" in node_proc.stdout and "骨科" in node_proc.stdout, "对比科室未正确显示"
        assert "排名" in node_proc.stdout or "排名" in node_proc.stdout, "排名信息未显示"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
