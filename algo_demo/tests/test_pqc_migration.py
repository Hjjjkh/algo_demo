"""后量子密码迁移规划场景（作业排序映射）单元测试。

覆盖：年份→时间槽换算、内置 6 条示例排期结果、并列时限导致的推迟、
自定义基准年、以及各类非法输入。所有数据均为示例数据。
"""

from __future__ import annotations

import unittest

from gui.scenarios.pqc_migration import (
    BASE_YEAR,
    MigrationSystem,
    deadline_year_to_slot,
    example_systems,
    plan_migration,
)


class TestDeadlineConversion(unittest.TestCase):
    """年份换算为时间槽。"""

    def test_basic(self) -> None:
        self.assertEqual(deadline_year_to_slot(2027), 1)
        self.assertEqual(deadline_year_to_slot(2035), 9)

    def test_custom_base_year(self) -> None:
        self.assertEqual(deadline_year_to_slot(2032, base_year=2030), 2)

    def test_year_not_after_base(self) -> None:
        with self.assertRaises(ValueError):
            deadline_year_to_slot(BASE_YEAR)
        with self.assertRaises(ValueError):
            deadline_year_to_slot(BASE_YEAR - 1)

    def test_non_integer_year(self) -> None:
        with self.assertRaises(ValueError):
            deadline_year_to_slot("2028")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            deadline_year_to_slot(True)  # type: ignore[arg-type]


class TestExamplePlan(unittest.TestCase):
    """内置 6 条示例的排期结果。"""

    def test_total_risk(self) -> None:
        plan = plan_migration(example_systems())
        self.assertAlmostEqual(plan.total_risk, 451.0)
        self.assertEqual(len(plan.scheduled), 6)
        self.assertEqual(len(plan.dropped), 0)

    def test_plan_years_ascending(self) -> None:
        plan = plan_migration(example_systems())
        years = [entry.planned_year for entry in plan.scheduled]
        self.assertEqual(years, [2027, 2028, 2029, 2030, 2031, 2032])

    def test_specific_slots(self) -> None:
        plan = plan_migration(example_systems())
        by_year = {entry.planned_year: entry.name for entry in plan.scheduled}
        self.assertEqual(by_year[2028], "VPN 远程接入（ECDH）")
        self.assertEqual(by_year[2029], "TLS 握手网关（RSA-2048）")
        self.assertEqual(by_year[2030], "内部 CA 根证书（RSA-4096）")

    def test_example_is_isolated(self) -> None:
        first = example_systems()
        first.clear()
        self.assertEqual(len(example_systems()), 6)


class TestPlanEdges(unittest.TestCase):
    """推迟、自定义基准年等边界。"""

    def test_all_same_deadline_drops_most(self) -> None:
        systems = [
            MigrationSystem("A", 2027, 10.0),
            MigrationSystem("B", 2027, 30.0),
            MigrationSystem("C", 2027, 20.0),
        ]
        plan = plan_migration(systems)
        self.assertEqual(len(plan.scheduled), 1)
        self.assertEqual(len(plan.dropped), 2)
        self.assertAlmostEqual(plan.total_risk, 30.0)
        self.assertEqual(plan.scheduled[0].name, "B")
        self.assertEqual(plan.scheduled[0].planned_year, 2027)

    def test_custom_base_year_planning(self) -> None:
        systems = [
            MigrationSystem("X", 2032, 5.0),
            MigrationSystem("Y", 2031, 6.0),
        ]
        plan = plan_migration(systems, base_year=2030)
        by_name = {entry.name: entry for entry in plan.scheduled}
        self.assertEqual(by_name["X"].slot, 2)
        self.assertEqual(by_name["X"].planned_year, 2032)
        self.assertEqual(by_name["Y"].slot, 1)
        self.assertEqual(by_name["Y"].planned_year, 2031)

    def test_entries_order_scheduled_then_dropped(self) -> None:
        systems = [
            MigrationSystem("A", 2027, 10.0),
            MigrationSystem("B", 2027, 30.0),
        ]
        plan = plan_migration(systems)
        self.assertTrue(plan.entries[0].scheduled)
        self.assertFalse(plan.entries[-1].scheduled)


class TestPlanInvalid(unittest.TestCase):
    """非法输入。"""

    def test_empty(self) -> None:
        with self.assertRaises(ValueError):
            plan_migration([])

    def test_empty_name(self) -> None:
        with self.assertRaises(ValueError):
            plan_migration([MigrationSystem("  ", 2028, 10.0)])

    def test_non_positive_risk(self) -> None:
        with self.assertRaises(ValueError):
            plan_migration([MigrationSystem("A", 2028, 0.0)])
        with self.assertRaises(ValueError):
            plan_migration([MigrationSystem("A", 2028, -1.0)])

    def test_non_numeric_risk(self) -> None:
        with self.assertRaises(ValueError):
            plan_migration([MigrationSystem("A", 2028, "x")])  # type: ignore[arg-type]

    def test_year_not_after_base(self) -> None:
        with self.assertRaises(ValueError):
            plan_migration([MigrationSystem("A", BASE_YEAR, 10.0)])

    def test_too_many_systems(self) -> None:
        systems = [MigrationSystem(f"S{i}", 2030, 1.0) for i in range(1000)]
        with self.assertRaises(ValueError):
            plan_migration(systems)


if __name__ == "__main__":
    unittest.main()
