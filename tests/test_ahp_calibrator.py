"""测试AHP权重自动校准模块"""
import pytest
import numpy as np
import yaml
import tempfile
import os
from pathlib import Path

from src.engine.ahp_calibrator import (
    AhpCalibrator,
    PairwiseMatrix,
    create_default_ahp_calibrator,
    create_calibrator_with_yaml,
    save_default_config,
)
from src.engine.factor_engine import FactorTypeEnum, AhpPairwiseComparator


class TestPairwiseMatrix:
    """测试PairwiseMatrix数据类"""

    def test_to_dict(self):
        """测试转换为字典"""
        factor_types = list(FactorTypeEnum)[:3]
        matrix = np.array([
            [1, 3, 5],
            [0.33, 1, 3],
            [0.2, 0.33, 1]
        ])
        pm = PairwiseMatrix(factor_types, matrix)

        data = pm.to_dict()

        assert "factors" in data
        assert "matrix" in data
        assert len(data["factors"]) == 3

    def test_from_dict(self):
        """测试从字典恢复"""
        data = {
            "factors": ["bed_size", "talent_structure", "workload"],
            "matrix": [
                [1, 3, 5],
                [0.33, 1, 3],
                [0.2, 0.33, 1]
            ]
        }
        pm = PairwiseMatrix.from_dict(data)

        assert len(pm.factor_types) == 3
        assert pm.matrix.shape == (3, 3)
        assert pm.factor_types[0] == FactorTypeEnum.BED_SIZE

    def test_roundtrip(self):
        """测试序列化和反序列化往返"""
        factor_types = list(FactorTypeEnum)
        comparator = AhpPairwiseComparator(factor_types)
        matrix = comparator.get_matrix()

        original = PairwiseMatrix(factor_types, matrix)
        data = original.to_dict()
        restored = PairwiseMatrix.from_dict(data)

        assert len(restored.factor_types) == len(original.factor_types)
        assert np.allclose(restored.matrix, original.matrix)


class TestAhpCalibrator:
    """测试AhpCalibrator校准器"""

    def test_create_default_calibrator(self):
        """测试创建默认校准器"""
        calibrator = create_default_ahp_calibrator()

        assert calibrator is not None
        assert len(calibrator.factor_types) == 6

    def test_get_default_matrix(self):
        """测试获取默认矩阵"""
        calibrator = AhpCalibrator()
        pm = calibrator.get_default_matrix()

        assert pm.matrix.shape == (6, 6)
        assert np.all(np.diag(pm.matrix) == 1)

    def test_validate_matrix_default(self):
        """测试默认矩阵一致性验证"""
        calibrator = AhpCalibrator()
        is_valid, cr = calibrator.validate_matrix()

        assert is_valid == True
        assert cr < 0.1

    def test_get_weights(self):
        """测试获取权重"""
        calibrator = AhpCalibrator()
        weights = calibrator.get_weights()

        assert len(weights) == 6
        assert abs(sum(weights.values()) - 1) < 0.001

        # 验证每个因子都有权重
        for ft in FactorTypeEnum:
            assert ft in weights

    def test_set_pairwise_comparison(self):
        """测试设置单个比较值"""
        calibrator = AhpCalibrator()
        calibrator.set_pairwise_comparison(0, 1, 3)

        matrix = calibrator._comparator.get_matrix()
        assert abs(matrix[0, 1] - 3) < 0.001
        assert abs(matrix[1, 0] - 1/3) < 0.001


class TestAhpCalibratorYaml:
    """测试YAML加载和保存"""

    def test_save_and_load_yaml(self):
        """测试保存和加载YAML"""
        calibrator = AhpCalibrator()
        default_matrix = calibrator.get_default_matrix()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            yaml_path = f.name

        try:
            calibrator.save_to_yaml(yaml_path, default_matrix)

            # 验证文件存在
            assert os.path.exists(yaml_path)

            # 验证加载
            new_calibrator = AhpCalibrator()
            loaded_matrix = new_calibrator.load_from_yaml(yaml_path)

            assert loaded_matrix.matrix.shape == (6, 6)
            assert np.allclose(loaded_matrix.matrix, default_matrix.matrix)
        finally:
            if os.path.exists(yaml_path):
                os.unlink(yaml_path)

    def test_load_from_yaml_with_custom_matrix(self):
        """测试加载自定义矩阵"""
        yaml_content = """
factors:
  - bed_size
  - talent_structure
  - workload
  - risk_factor
  - turnover_rate
  - night_shift
matrix:
  - [1, 3, 5, 7, 9, 9]
  - [0.33, 1, 3, 5, 7, 9]
  - [0.2, 0.33, 1, 3, 5, 7]
  - [0.14, 0.2, 0.33, 1, 3, 5]
  - [0.11, 0.14, 0.2, 0.33, 1, 3]
  - [0.11, 0.11, 0.14, 0.2, 0.33, 1]
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write(yaml_content)
            yaml_path = f.name

        try:
            calibrator = AhpCalibrator()
            pm = calibrator.load_from_yaml(yaml_path)

            assert pm.matrix.shape == (6, 6)
            # Note: set_comparison computes reciprocal for opposite position
            # So matrix[0,1] = 1/matrix[1,0] = 1/0.33 ≈ 3.03
            assert abs(pm.matrix[0, 1] - 3.03) < 0.01  # Check the reciprocal value

            # 验证一致性
            is_valid, cr = calibrator.validate_matrix(pm)
            assert cr < 0.1
        finally:
            if os.path.exists(yaml_path):
                os.unlink(yaml_path)

    def test_load_from_yaml_file_not_found(self):
        """测试加载不存在的文件"""
        calibrator = AhpCalibrator()

        with pytest.raises(FileNotFoundError):
            calibrator.load_from_yaml("/nonexistent/path/ahp.yaml")

    def test_load_from_yaml_invalid_format(self):
        """测试加载格式错误的YAML（维度不匹配）"""
        yaml_content = """
factors:
  - bed_size
  - talent_structure
  - workload
matrix:
  - [1, 3]
  - [0.33, 1]
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write(yaml_content)
            yaml_path = f.name

        try:
            calibrator = AhpCalibrator()
            with pytest.raises(ValueError):
                calibrator.load_from_yaml(yaml_path)
        finally:
            if os.path.exists(yaml_path):
                os.unlink(yaml_path)


class TestCreateCalibratorWithYaml:
    """测试从YAML创建校准器"""

    def test_create_with_default_yaml(self):
        """测试从默认配置创建"""
        # First save the default config
        if not os.path.exists("config"):
            os.makedirs("config")
        config_path = save_default_config("config")

        calibrator, weights = create_calibrator_with_yaml(config_path)

        assert calibrator is not None
        assert len(weights) == 6
        assert abs(sum(weights.values()) - 1) < 0.001


class TestSaveDefaultConfig:
    """测试保存默认配置"""

    def test_save_default_config(self):
        """测试保存默认配置"""
        config_path = save_default_config("config")

        assert os.path.exists(config_path)

        # 验证可以加载
        calibrator = AhpCalibrator()
        pm = calibrator.load_from_yaml(config_path)

        assert pm.matrix.shape == (6, 6)

        # 清理
        if os.path.exists(config_path):
            os.unlink(config_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])