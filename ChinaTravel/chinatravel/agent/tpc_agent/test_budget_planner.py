#!/usr/bin/env python3
"""
预算规划器测试
"""

import sys
import os

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from budget_planner import BudgetPlanner
from UserPreferences import UserPreferences


def test_budget_planner_initialization():
    """测试预算规划器初始化"""
    print("测试预算规划器初始化...")
    
    # 创建用户偏好设置
    user_preferences = UserPreferences()
    user_preferences.budget_constraint['total_budget'] = 1000
    user_preferences.budget_constraint['accommodation_budget'] = 400
    user_preferences.budget_constraint['food_budget'] = 300
    
    # 创建预算规划器
    budget_planner = BudgetPlanner(user_preferences, people_number=2)
    
    # 检查预算是否正确初始化（考虑人数）
    assert budget_planner.total_budget == 2000, f"总预算应为2000，实际为{budget_planner.total_budget}"
    assert budget_planner.accommodation_budget == 800, f"住宿预算应为800，实际为{budget_planner.accommodation_budget}"
    assert budget_planner.food_budget == 600, f"餐饮预算应为600，实际为{budget_planner.food_budget}"
    
    print("预算规划器初始化测试通过!")


def test_budget_updates():
    """测试预算更新"""
    print("测试预算更新...")
    
    # 创建预算规划器
    budget_planner = BudgetPlanner()
    budget_planner.total_budget = 1000
    budget_planner.accommodation_budget = 400
    
    # 更新预算
    budget_planner.update_budget(100, 'accommodation')
    budget_planner.update_budget(50, 'food')
    
    # 检查预算更新是否正确
    assert budget_planner.used_total_budget == 150, f"已用总预算应为150，实际为{budget_planner.used_total_budget}"
    assert budget_planner.used_accommodation_budget == 100, f"已用住宿预算应为100，实际为{budget_planner.used_accommodation_budget}"
    assert budget_planner.used_food_budget == 50, f"已用餐饮预算应为50，实际为{budget_planner.used_food_budget}"
    
    print("预算更新测试通过!")


def test_budget_availability():
    """测试预算可用性检查"""
    print("测试预算可用性检查...")
    
    # 创建预算规划器
    budget_planner = BudgetPlanner()
    budget_planner.total_budget = 1000
    budget_planner.accommodation_budget = 400
    
    # 检查预算是否足够
    assert budget_planner.check_budget_availability(100, 'accommodation') == True, "100元住宿预算应该足够"
    assert budget_planner.check_budget_availability(500, 'accommodation') == False, "500元住宿预算应该不足"
    assert budget_planner.check_budget_availability(1100) == False, "1100元总预算应该不足"
    
    print("预算可用性检查测试通过!")


def test_remaining_budget():
    """测试剩余预算计算"""
    print("测试剩余预算计算...")
    
    # 创建预算规划器
    budget_planner = BudgetPlanner()
    budget_planner.total_budget = 1000
    budget_planner.accommodation_budget = 400
    
    # 使用部分预算
    budget_planner.update_budget(100, 'accommodation')
    budget_planner.update_budget(50)
    
    # 检查剩余预算
    remaining_total = budget_planner.get_remaining_budget()
    remaining_accommodation = budget_planner.get_remaining_budget('accommodation')
    
    assert remaining_total == 850, f"剩余总预算应为850，实际为{remaining_total}"
    assert remaining_accommodation == 300, f"剩余住宿预算应为300，实际为{remaining_accommodation}"
    
    print("剩余预算计算测试通过!")


def test_budget_summary():
    """测试预算摘要"""
    print("测试预算摘要...")
    
    # 创建预算规划器
    budget_planner = BudgetPlanner()
    budget_planner.total_budget = 1000
    budget_planner.accommodation_budget = 400
    budget_planner.food_budget = 300
    
    # 使用部分预算
    budget_planner.update_budget(100, 'accommodation')
    budget_planner.update_budget(50, 'food')
    
    # 获取预算摘要
    summary = budget_planner.get_budget_summary()
    
    # 检查摘要内容
    assert summary['total']['allocated'] == 1000, "总预算应为1000"
    assert summary['total']['used'] == 150, "已用总预算应为150"
    assert summary['accommodation']['allocated'] == 400, "住宿预算应为400"
    assert summary['accommodation']['used'] == 100, "已用住宿预算应为100"
    assert summary['food']['allocated'] == 300, "餐饮预算应为300"
    assert summary['food']['used'] == 50, "已用餐饮预算应为50"
    
    print("预算摘要测试通过!")


if __name__ == "__main__":
    print("开始测试预算规划器...")
    
    try:
        test_budget_planner_initialization()
        test_budget_updates()
        test_budget_availability()
        test_remaining_budget()
        test_budget_summary()
        
        print("\n所有测试通过!")
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()