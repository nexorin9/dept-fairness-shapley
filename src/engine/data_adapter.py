"""数据适配层 - 多源台账导入"""
import json
import random
from enum import Enum
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class DataSourceEnum(Enum):
    """数据来源枚举"""
    HIS = "his"  # 医院信息系统
    HR = "hr"    # 人事系统
    QC = "qc"    # 质控系统


@dataclass
class DeptDataRecord:
    """科室基础信息数据类"""
    dept_name: str
    # 床位规模
    bed_count: int
    # 人才结构
    chief_count: int      # 主任医师
    associate_count: int # 副主任医师
    attending_count: int  # 主治医师
    resident_count: int   # 住院医师
    # 工作强度
    outpatient_count: int  # 月门诊量
    inpatient_count: int   # 月住院量
    surgery_count: int     # 月手术量
    # 收入
    monthly_income: float   # 月收入（万元）
    # 质控评分
    qc_score: float          # 质控评分（0-100）
    # 夜班
    night_shift_count: int  # 月夜班次数
    # 离职
    turnover_count: int      # 年离职人数
    # 风险系数
    risk_factor: float       # 风险系数（0-1）
    # 员工总数
    total_staff: int


class HisDataAdapter:
    """HIS业务数据适配器"""

    def load(self, dept_name: Optional[str] = None) -> List[Dict]:
        """读取HIS业务数据（工作量、收入）"""
        logger.info(f"从HIS加载数据，科室：{dept_name or '全部'}")
        # 实际场景：从HIS数据库或API读取
        return []

    def get_workload(self, dept_name: str) -> Dict:
        """获取科室工作量数据"""
        return {
            "outpatient_count": random.randint(800, 3000),
            "inpatient_count": random.randint(200, 800),
            "surgery_count": random.randint(50, 200),
            "monthly_income": random.uniform(100, 500),
        }


class HrDataAdapter:
    """人事排班数据适配器"""

    def load(self, dept_name: Optional[str] = None) -> List[Dict]:
        """读取人事排班数据（夜班、离职）"""
        logger.info(f"从HR加载数据，科室：{dept_name or '全部'}")
        return []

    def get_shift_data(self, dept_name: str) -> Dict:
        """获取排班数据"""
        return {
            "night_shift_count": random.randint(4, 15),
            "turnover_count": random.randint(0, 3),
        }


class QcDataAdapter:
    """质控评分数据适配器"""

    def load(self, dept_name: Optional[str] = None) -> List[Dict]:
        """读取质控评分数据"""
        logger.info(f"从QC加载数据，科室：{dept_name or '全部'}")
        return []

    def get_qc_score(self, dept_name: str) -> Dict:
        """获取质控评分"""
        return {
            "qc_score": random.uniform(70, 95),
            "risk_factor": random.uniform(0.3, 0.9),
        }


class DataMerger:
    """多源数据合并器"""

    @staticmethod
    def merge(his_data: List[Dict], hr_data: List[Dict], qc_data: List[Dict]) -> List[DeptDataRecord]:
        """合并多源数据到统一列表"""
        logger.info(f"合并多源数据：HIS={len(his_data)}, HR={len(hr_data)}, QC={len(qc_data)}")
        records = []
        # 实际场景：从各数据源提取并合并
        return records

    @staticmethod
    def to_dataframe(records: List[DeptDataRecord]) -> Dict:
        """转换为DataFrame兼容格式"""
        return {
            "dept_names": [r.dept_name for r in records],
            "bed_counts": [r.bed_count for r in records],
            "chief_counts": [r.chief_count for r in records],
            "associate_counts": [r.associate_count for r in records],
            "attending_counts": [r.attending_count for r in records],
            "resident_counts": [r.resident_count for r in records],
            "outpatient_counts": [r.outpatient_count for r in records],
            "inpatient_counts": [r.inpatient_count for r in records],
            "surgery_counts": [r.surgery_count for r in records],
            "monthly_incomes": [r.monthly_income for r in records],
            "qc_scores": [r.qc_score for r in records],
            "night_shift_counts": [r.night_shift_count for r in records],
            "turnover_counts": [r.turnover_count for r in records],
            "risk_factors": [r.risk_factor for r in records],
            "total_staffs": [r.total_staff for r in records],
        }


def simulate_sample_data() -> List[DeptDataRecord]:
    """生成示例科室数据"""
    logger.info("生成模拟科室数据")

    depts = [
        "急诊科", "心内科", "骨科", "神经内科", "呼吸内科",
        "普外科", "泌尿外科", "妇产科", "儿科", "重症医学科"
    ]

    records = []
    for dept in depts:
        # 随机生成数据，但保持合理性
        total_staff = random.randint(30, 150)
        bed_count = int(total_staff * 0.6)

        record = DeptDataRecord(
            dept_name=dept,
            bed_count=bed_count,
            chief_count=random.randint(1, 5),
            associate_count=random.randint(3, 10),
            attending_count=random.randint(5, 20),
            resident_count=random.randint(5, 25),
            outpatient_count=random.randint(1000, 5000),
            inpatient_count=random.randint(300, 1200),
            surgery_count=random.randint(100, 500),
            monthly_income=random.uniform(200, 1000),
            qc_score=random.uniform(75, 95),
            night_shift_count=random.randint(8, 25),
            turnover_count=random.randint(0, 5),
            risk_factor=random.uniform(0.4, 0.95),
            total_staff=total_staff,
        )
        records.append(record)

    return records


def load_dept_data(dept_name: str, use_simulated: bool = True) -> Optional[DeptDataRecord]:
    """加载指定科室数据"""
    if use_simulated:
        all_records = simulate_sample_data()
        for record in all_records:
            if record.dept_name == dept_name:
                return record
        return None
    else:
        his = HisDataAdapter()
        hr = HrDataAdapter()
        qc = QcDataAdapter()
        # 实际场景：加载真实数据
        return None


def save_dept_records(records: List[DeptDataRecord], filepath: str) -> None:
    """保存科室数据到JSON文件"""
    data = [asdict(r) for r in records]
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    logger.info(f"数据已保存到 {filepath}")


def load_dept_records(filepath: str) -> List[DeptDataRecord]:
    """从JSON文件加载科室数据"""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    records = [DeptDataRecord(**d) for d in data]
    logger.info(f"从 {filepath} 加载了 {len(records)} 条记录")
    return records