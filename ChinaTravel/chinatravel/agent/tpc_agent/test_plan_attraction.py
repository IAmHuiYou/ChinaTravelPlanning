#!/usr/bin/env python3
"""
测试 plan_attraction 模块的函数
"""

import sys
import os

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

# 直接从文件导入
from UserPreferences import UserPreferences
from plan_attraction import AttractionPlanner


class MockBudgetTracker:
    """模拟预算跟踪器"""
    def __init__(self):
        self.total_budget = 0
        
    def update_budget(self, cost):
        self.total_budget += cost


class MockConstraintChecker:
    """模拟约束检查器"""
    def __init__(self):
        pass
        
    def check_constraints(self, activity, preferences, start_time, budget_tracker):
        # 简单的约束检查，总是返回True
        return True
        
    def calculate_priority_score(self, attraction, preferences, distance_rank=1):
        # 简单的优先级评分计算
        return 100 - distance_rank


class MockDayPlanner:
    """模拟日计划器"""
    def __init__(self):
        self.tpc_agent = MockTPCAgent()
        self.constraint_checker = MockConstraintChecker()


class MockTPCAgent:
    """模拟TPC Agent"""
    def __init__(self):
        self.env = MockEnv()


class MockEnv:
    """模拟环境"""
    def __call__(self, cmd_str):
        # 模拟环境调用结果
        if "goto" in cmd_str:
            # 返回模拟的交通信息
            return {
                "success": True,
                "data": [{
                    "end_time": "10:30",
                    "cost": 20,
                    "distance": 5.5
                }]
            }
        elif "attractions_nearby" in cmd_str:
            # 返回模拟的附近景点信息，使用类似DataFrame的结构
            class MockDataFrame:
                def __init__(self, data):
                    self.data = data
                    
                def iterrows(self):
                    for i, row in enumerate(self.data):
                        # 创建一个模拟的Series对象
                        class MockSeries:
                            def to_dict(self):
                                return self.data
                                
                        mock_series = MockSeries()
                        mock_series.data = row
                        yield i, mock_series
                        
            return {
                "success": True,
                "data": MockDataFrame([{
                    "name": "上海迪士尼度假区",
                    "price": 100,
                    "recommendmintime": 2.5
                }])
            }
        elif "attractions_keys" in cmd_str:
            return {
                "success": True,
                "data": [("上海迪士尼度假区", "主题公园")]
            }
        elif "attractions_select" in cmd_str:
            import pandas as pd
            data = pd.DataFrame([{
                "name": "上海迪士尼度假区",
                "price": 100,
                "recommendmintime": 2.5
            }])
            return {
                "success": True,
                "data": data
            }
        return {"success": True, "data": []}


def test_plan_single_attraction():
    """测试 _plan_single_attraction 方法"""
    print("测试 _plan_single_attraction 方法...")
    
    # 创建模拟对象
    day_planner = MockDayPlanner()
    attraction_planner = AttractionPlanner(day_planner)
    
    # 创建测试数据
    attraction = {
        'name': '上海迪士尼度假区',
        'price': 100,
        'recommendmintime': 2.5
    }
    
    start_time = "10:00"
    current_location = "上海火车站"
    
    preferences = UserPreferences()
    budget_tracker = MockBudgetTracker()
    full_itinerary = {
        'target_city': '上海'
    }
    
    # 调用方法
    result = attraction_planner._plan_single_attraction(
        attraction, start_time, current_location, preferences, budget_tracker, full_itinerary
    )
    
    # 输出结果
    print("结果:", result)
    
    # 验证结果
    assert result is not None, "结果不应为 None"
    assert result['type'] == 'attraction', "活动类型应为 attraction"
    assert result['position'] == '上海迪士尼度假区', "位置应为上海迪士尼度假区"
    assert result['cost'] == 100, "费用应为 100"
    assert 'transport' in result, "应包含 transport 字段"
    
    print("_plan_single_attraction 测试通过!")


def test_plan_attraction():
    """测试 plan_attraction 方法"""
    print("测试 plan_attraction 方法...")
    
    # 创建模拟对象
    day_planner = MockDayPlanner()
    attraction_planner = AttractionPlanner(day_planner)
    
    # 创建测试数据
    start_time = "10:00"
    current_location = "上海火车站"
    target_duration = 3.0
    latest_start = "18:00"
    
    preferences = UserPreferences()
    budget_tracker = MockBudgetTracker()
    full_itinerary = {
        'target_city': '上海'
    }
    
    # 调用方法
    result = attraction_planner.plan_attraction(
        start_time, current_location, target_duration, latest_start, 
        preferences, budget_tracker, full_itinerary
    )
    
    # 输出结果
    print("结果:", result)
    
    # 验证结果
    assert result is not None, "结果不应为 None"
    assert result['type'] == 'attraction', "活动类型应为 attraction"
    assert 'transport' in result, "应包含 transport 字段"
    
    print("plan_attraction 测试通过!")


if __name__ == "__main__":
    print("开始测试 plan_attraction 模块...")
    
    try:
        test_plan_single_attraction()
        test_plan_attraction()
        
        print("\n所有测试通过!")
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()