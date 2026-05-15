"""测试数据适配层"""
import sys
import os

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.engine.data_adapter import (
    DataSourceEnum,
    DeptDataRecord,
    HisDataAdapter,
    HrDataAdapter,
    QcDataAdapter,
    DataMerger,
    simulate_sample_data,
    load_dept_data,
    save_dept_records,
    load_dept_records,
)


def test_simulate_sample_data():
    """测试模拟数据生成"""
    records = simulate_sample_data()
    assert len(records) == 10, f"期望10个科室，实际{len(records)}"
    for r in records:
        assert r.dept_name is not None
        assert r.bed_count > 0
        assert r.total_staff > 0
    print(f"✓ 模拟数据生成成功：{len(records)} 个科室")


def test_load_dept_data():
    """测试加载指定科室数据"""
    record = load_dept_data("急诊科", use_simulated=True)
    assert record is not None, "急诊科数据不应为空"
    assert record.dept_name == "急诊科"
    print(f"✓ 加载急诊科数据成功：床位数={record.bed_count}")


def test_data_source_enum():
    """测试数据源枚举"""
    assert DataSourceEnum.HIS.value == "his"
    assert DataSourceEnum.HR.value == "hr"
    assert DataSourceEnum.QC.value == "qc"
    print("✓ 数据源枚举正常")


def test_data_merger():
    """测试数据合并"""
    records = simulate_sample_data()
    data_dict = DataMerger.to_dataframe(records)
    assert "dept_names" in data_dict
    assert len(data_dict["dept_names"]) == 10
    print("✓ 数据合并器正常")


def test_save_and_load():
    """测试数据保存和加载"""
    records = simulate_sample_data()
    test_file = "/tmp/test_depts.json"
    save_dept_records(records, test_file)

    loaded = load_dept_records(test_file)
    assert len(loaded) == len(records)
    assert loaded[0].dept_name == records[0].dept_name
    print("✓ 数据保存和加载正常")

    # 清理
    if os.path.exists(test_file):
        os.remove(test_file)


if __name__ == "__main__":
    test_data_source_enum()
    test_simulate_sample_data()
    test_load_dept_data()
    test_data_merger()
    test_save_and_load()
    print("\n所有测试通过！")