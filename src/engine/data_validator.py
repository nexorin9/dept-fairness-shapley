"""数据验证和异常检测模块"""
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class ValidationIssue:
    """验证问题记录"""
    dept_name: str
    issue_type: str  # MISSING, OUTLIER, INCONSISTENT
    field_name: str
    message: str
    severity: str = "WARNING"  # WARNING, ERROR


@dataclass
class ValidationReport:
    """验证报告汇总"""
    issues: List[ValidationIssue] = field(default_factory=list)
    total_checked: int = 0
    departments_with_issues: int = 0

    def add_issue(self, issue: ValidationIssue) -> None:
        """添加一个问题"""
        self.issues.append(issue)

    def get_warnings(self) -> List[ValidationIssue]:
        """获取所有警告"""
        return [i for i in self.issues if i.severity == "WARNING"]

    def get_errors(self) -> List[ValidationIssue]:
        """获取所有错误"""
        return [i for i in self.issues if i.severity == "ERROR"]

    def has_critical_issues(self) -> bool:
        """是否有严重问题"""
        return len(self.get_errors()) > 0

    def summary(self) -> Dict:
        """生成汇总信息"""
        return {
            "total_checked": self.total_checked,
            "departments_with_issues": self.departments_with_issues,
            "total_issues": len(self.issues),
            "warnings": len(self.get_warnings()),
            "errors": len(self.get_errors()),
        }


class DataIntegrityChecker:
    """数据完整性检查器"""

    # 各字段允许的最小非空率
    MIN_COMPLETENESS_RATIO = 0.7

    def __init__(self, min_ratio: float = None):
        self.min_ratio = min_ratio or self.MIN_COMPLETENESS_RATIO

    def check(self, records: List) -> ValidationReport:
        """检查数据完整性"""
        report = ValidationReport()
        report.total_checked = len(records)

        if not records:
            report.add_issue(ValidationIssue(
                dept_name="N/A",
                issue_type="MISSING",
                field_name="ALL",
                message="数据集为空",
                severity="ERROR"
            ))
            return report

        # 获取所有字段
        fields = self._get_fields(records)
        dept_issues = set()

        for field in fields:
            missing_count = 0
            for record in records:
                value = self._get_field_value(record, field)
                if value is None or value == "" or value == 0:
                    missing_count += 1

            completeness = 1.0 - (missing_count / len(records)) if len(records) > 0 else 0

            if completeness < self.min_ratio:
                issue = ValidationIssue(
                    dept_name="ALL",
                    issue_type="MISSING",
                    field_name=field,
                    message=f"字段 {field} 完整率仅 {completeness:.1%}（最低要求 {self.min_ratio:.1%}）",
                    severity="WARNING" if completeness >= 0.5 else "ERROR"
                )
                report.add_issue(issue)
                dept_issues.add("ALL")

        report.departments_with_issues = len(dept_issues)
        return report

    def _get_fields(self, records: List) -> List[str]:
        """获取所有字段名"""
        if hasattr(records[0], '__dataclass_fields__'):
            return list(records[0].__dataclass_fields__.keys())
        elif isinstance(records[0], dict):
            return list(records[0].keys())
        return []

    def _get_field_value(self, record, field: str):
        """获取字段值"""
        if hasattr(record, field):
            return getattr(record, field)
        elif isinstance(record, dict):
            return record.get(field)
        return None


class OutlierDetector:
    """异常值检测器（基于3σ原则）"""

    def __init__(self, sigma_threshold: float = 3.0):
        self.sigma_threshold = sigma_threshold

    def check(self, records: List, dept_name: str = None) -> ValidationReport:
        """检测异常值"""
        report = ValidationReport()
        report.total_checked = len(records)

        if not records:
            return report

        # 数值型字段
        numeric_fields = [
            'bed_count', 'chief_count', 'associate_count', 'attending_count',
            'resident_count', 'outpatient_count', 'inpatient_count',
            'surgery_count', 'monthly_income', 'qc_score',
            'night_shift_count', 'turnover_count', 'risk_factor', 'total_staff'
        ]

        for field in numeric_fields:
            values = []
            for record in records:
                value = self._get_field_value(record, field)
                if value is not None:
                    values.append(value)

            if len(values) < 3:
                continue

            mean = np.mean(values)
            std = np.std(values)

            if std == 0:
                continue

            for i, record in enumerate(records):
                value = self._get_field_value(record, field)
                if value is None:
                    continue

                z_score = abs((value - mean) / std)
                if z_score > self.sigma_threshold:
                    d_name = self._get_dept_name(record)
                    issue = ValidationIssue(
                        dept_name=d_name,
                        issue_type="OUTLIER",
                        field_name=field,
                        message=f"{field} 值 {value} 超出3σ范围（均值={mean:.2f}, 标准差={std:.2f}, Z-score={z_score:.2f}）",
                        severity="WARNING"
                    )
                    report.add_issue(issue)

        report.departments_with_issues = len(set(i.dept_name for i in report.issues))
        return report

    def _get_field_value(self, record, field: str):
        """获取字段值"""
        if hasattr(record, field):
            return getattr(record, field)
        elif isinstance(record, dict):
            return record.get(field)
        return None

    def _get_dept_name(self, record) -> str:
        """获取科室名"""
        if hasattr(record, 'dept_name'):
            return record.dept_name
        elif isinstance(record, dict):
            return record.get('dept_name', 'UNKNOWN')
        return 'UNKNOWN'


class ConsistencyChecker:
    """一致性检查器：检查同一科室多系统数据一致性"""

    # 允许的合理范围
    REASONABLE_RANGES = {
        'bed_count': (0, 500),
        'total_staff': (5, 500),
        'chief_count': (0, 20),
        'associate_count': (0, 50),
        'attending_count': (0, 100),
        'resident_count': (0, 100),
        'outpatient_count': (0, 20000),
        'inpatient_count': (0, 5000),
        'surgery_count': (0, 2000),
        'monthly_income': (0, 10000),
        'qc_score': (0, 100),
        'night_shift_count': (0, 50),
        'turnover_count': (0, 20),
        'risk_factor': (0, 1),
    }

    def check(self, records: List) -> ValidationReport:
        """检查数据一致性"""
        report = ValidationReport()
        report.total_checked = len(records)

        if not records:
            return report

        # 1. 检查床位与员工总数的合理性（床位约等于员工数*0.6）
        for record in records:
            bed_count = self._get_field_value(record, 'bed_count')
            total_staff = self._get_field_value(record, 'total_staff')
            dept_name = self._get_dept_name(record)

            if bed_count and total_staff:
                ratio = bed_count / total_staff if total_staff > 0 else 0
                if ratio < 0.2 or ratio > 1.5:
                    report.add_issue(ValidationIssue(
                        dept_name=dept_name,
                        issue_type="INCONSISTENT",
                        field_name="bed_count/total_staff",
                        message=f"床位数({bed_count})与员工总数({total_staff})比例异常，比例={ratio:.2f}",
                        severity="WARNING"
                    ))

        # 2. 检查职称分布合理性（主任 < 副主任 < 主治 < 住院）
        for record in records:
            dept_name = self._get_dept_name(record)
            chief = self._get_field_value(record, 'chief_count') or 0
            associate = self._get_field_value(record, 'associate_count') or 0
            attending = self._get_field_value(record, 'attending_count') or 0
            resident = self._get_field_value(record, 'resident_count') or 0

            if chief > associate:
                report.add_issue(ValidationIssue(
                    dept_name=dept_name,
                    issue_type="INCONSISTENT",
                    field_name="chief_count/associate_count",
                    message=f"主任医师数量({chief})不应多于副主任医师({associate})",
                    severity="WARNING"
                ))

            if associate > attending:
                report.add_issue(ValidationIssue(
                    dept_name=dept_name,
                    issue_type="INCONSISTENT",
                    field_name="associate_count/attending_count",
                    message=f"副主任医师数量({associate})不应多于主治医师({attending})",
                    severity="WARNING"
                ))

            if attending > resident:
                report.add_issue(ValidationIssue(
                    dept_name=dept_name,
                    issue_type="INCONSISTENT",
                    field_name="attending_count/resident_count",
                    message=f"主治医师数量({attending})不应多于住院医师({resident})",
                    severity="WARNING"
                ))

        # 3. 检查各字段是否在合理范围内
        for record in records:
            dept_name = self._get_dept_name(record)
            for field, (min_val, max_val) in self.REASONABLE_RANGES.items():
                value = self._get_field_value(record, field)
                if value is not None and (value < min_val or value > max_val):
                    report.add_issue(ValidationIssue(
                        dept_name=dept_name,
                        issue_type="INCONSISTENT",
                        field_name=field,
                        message=f"{field} 值 {value} 超出合理范围 [{min_val}, {max_val}]",
                        severity="WARNING"
                    ))

        report.departments_with_issues = len(set(i.dept_name for i in report.issues))
        return report

    def _get_field_value(self, record, field: str):
        """获取字段值"""
        if hasattr(record, field):
            return getattr(record, field)
        elif isinstance(record, dict):
            return record.get(field)
        return None

    def _get_dept_name(self, record) -> str:
        """获取科室名"""
        if hasattr(record, 'dept_name'):
            return record.dept_name
        elif isinstance(record, dict):
            return record.get('dept_name', 'UNKNOWN')
        return 'UNKNOWN'


def raise_warning(report: ValidationReport) -> None:
    """在控制台输出警告信息"""
    if not report.issues:
        logger.info("数据验证通过，未发现问题")
        return

    summary = report.summary()
    logger.warning(f"数据验证发现问题：{summary['departments_with_issues']}/{summary['total_checked']} 个科室存在问题，共 {summary['total_issues']} 个问题（{summary['errors']} 个错误，{summary['warnings']} 个警告）")

    for issue in report.issues:
        prefix = "❌" if issue.severity == "ERROR" else "⚠️ "
        logger.warning(f"{prefix}[{issue.dept_name}] {issue.field_name}: {issue.message}")


def validate_all(records: List) -> ValidationReport:
    """运行所有验证检查"""
    report = ValidationReport()
    report.total_checked = len(records)

    if not records:
        report.add_issue(ValidationIssue(
            dept_name="N/A",
            issue_type="MISSING",
            field_name="ALL",
            message="数据集为空",
            severity="ERROR"
        ))
        return report

    # 1. 完整性检查
    integrity_checker = DataIntegrityChecker()
    integrity_report = integrity_checker.check(records)
    report.departments_with_issues += integrity_report.departments_with_issues

    # 2. 异常值检测
    outlier_detector = OutlierDetector()
    outlier_report = outlier_detector.check(records)
    for issue in outlier_report.issues:
        report.add_issue(issue)

    # 3. 一致性检查
    consistency_checker = ConsistencyChecker()
    consistency_report = consistency_checker.check(records)
    for issue in consistency_report.issues:
        report.add_issue(issue)

    # 去重
    seen = set()
    unique_issues = []
    for issue in report.issues:
        key = (issue.dept_name, issue.issue_type, issue.field_name, issue.message)
        if key not in seen:
            seen.add(key)
            unique_issues.append(issue)
    report.issues = unique_issues

    report.departments_with_issues = len(set(i.dept_name for i in report.issues))
    return report