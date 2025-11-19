#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import json

# 添加项目路径到sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_dir))))
if project_root not in sys.path:
    sys.path.append(project_root)

# 直接导入需要的模块
try:
    from ChinaTravel.chinatravel.agent.tpc_agent.tpc_llm import TPCLLM
    from ChinaTravel.chinatravel.agent.tpc_agent.parser import Parser
    from ChinaTravel.chinatravel.agent.tpc_agent.UserPreferences import UserPreferences
    llm_available = True
    print("成功导入LLM模块")
except ImportError as e:
    print(f"导入模块失败: {e}")
    llm_available = False

def test_single_data():
    """
    测试单条数据的解析
    """
    print("=" * 50)
    print("测试单条数据解析")
    print("=" * 50)
    
    if not llm_available:
        print("LLM模块不可用")
        return
    
    try:
        # 初始化组件
        llm = TPCLLM()
        parser = Parser(llm=llm)
        user_preferences = UserPreferences()
        
        # 读取单条测试数据
        data_file = os.path.join(project_root, "ChinaTravel", "chinatravel", "data", "tpc_phase2_data", "tpc_phase2_data", "20250411114105139678.json")
        
        if not os.path.exists(data_file):
            print(f"数据文件不存在: {data_file}")
            return
        
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        #print(f"原始数据: {data}")
        
        # 获取自然语言输入
        user_input = data.get('nature_language', '')
        print(f"用户输入: {user_input}")
        
        # 创建完整行程字典
        full_itinerary = {
            "people_number": None,
            "start_city": None,
            "target_city": None,
            "days": None,
            "itinerary": []
        }
        
        # 调用parser解析
        print("\n开始调用LLM解析...")
        parser_result = parser.parse(user_input, user_preferences, None, full_itinerary)
        
        print(f"\n解析结果 - 基本信息:")
        print(f"  人数: {full_itinerary['people_number']}")
        print(f"  出发地: {full_itinerary['start_city']}")
        print(f"  目的地: {full_itinerary['target_city']}")
        print(f"  天数: {full_itinerary['days']}")
        
        print(f"\n解析结果 - 用户偏好:")
        print(f"  住宿偏好: {user_preferences.accommodation_preferences}")
        print(f"  交通偏好: {user_preferences.transport_preferences}")
        print(f"  餐饮偏好: {user_preferences.dining_preferences}")
        print(f"  景点偏好: {user_preferences.attraction_constraints}")
        print(f"  预算约束: {user_preferences.budget_constraint}")
        
    except Exception as e:
        print(f"测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

def test_multiple_data(count=20):
    """
    测试多条数据的解析（注释掉不使用）
    """
    print("=" * 50)
    print(f"测试{count}条数据解析")
    print("=" * 50)
    
    if not llm_available:
        print("LLM模块不可用，跳过多条数据测试")
        return
    
    try:
        # 初始化组件
        llm = TPCLLM()
        parser = Parser(llm=llm)
        
        # 数据目录
        data_dir = os.path.join(project_root, "ChinaTravel", "chinatravel", "data", "tpc_phase2_data", "tpc_phase2_data")
        
        if not os.path.exists(data_dir):
            print(f"数据目录不存在: {data_dir}")
            return
        
        # 获取所有json文件
        json_files = [f for f in os.listdir(data_dir) if f.endswith('.json')]
        
        # 只测试前count条
        test_files = json_files[:count]
        
        results = []
        
        for i, filename in enumerate(test_files):
            print(f"\n--- 测试第{i+1}条数据: {filename} ---")
            
            # 读取数据
            file_path = os.path.join(data_dir, filename)
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 获取自然语言输入
            user_input = data.get('nature_language', '')
            print(f"用户输入: {user_input}")
            
            # 初始化用户偏好
            user_preferences = UserPreferences()
            
            # 创建完整行程字典
            full_itinerary = {
                "people_number": None,
                "start_city": None,
                "target_city": None,
                "days": None,
                "itinerary": []
            }
            
            # 调用parser解析
            parser_result = parser.parse(user_input, user_preferences, None, full_itinerary)
            
            # 收集结果
            result = {
                'uid': data.get('uid', ''),
                'basic_info': {
                    'people_number': full_itinerary['people_number'],
                    'start_city': full_itinerary['start_city'],
                    'target_city': full_itinerary['target_city'],
                    'days': full_itinerary['days']
                },
                'preferences': {
                    'accommodation': user_preferences.accommodation_preferences,
                    'transport': user_preferences.transport_preferences,
                    'dining': user_preferences.dining_preferences,
                    'attraction': user_preferences.attraction_constraints,
                    'budget': user_preferences.budget_constraint
                }
            }
            results.append(result)
            
            # 输出基本信息
            print(f"基本信息: 人数={full_itinerary['people_number']}, "
                  f"出发地={full_itinerary['start_city']}, "
                  f"目的地={full_itinerary['target_city']}, "
                  f"天数={full_itinerary['days']}")
            
            # 输出偏好信息（简化输出）
            if any(user_preferences.accommodation_preferences.values()):
                print(f"住宿偏好: {user_preferences.accommodation_preferences}")
            
            if any(user_preferences.transport_preferences.values()):
                print(f"交通偏好: {user_preferences.transport_preferences}")
                
            if any(user_preferences.dining_preferences.values()):
                print(f"餐饮偏好: {user_preferences.dining_preferences}")
                
            if any(user_preferences.attraction_constraints.values()):
                print(f"景点偏好: {user_preferences.attraction_constraints}")
                
            if any(user_preferences.budget_constraint.values()):
                print(f"预算约束: {user_preferences.budget_constraint}")
        
        # 输出汇总结果
        print(f"\n总共测试了 {len(results)} 条数据")
        return results
        
    except Exception as e:
        print(f"测试多条数据时出现错误: {e}")
        import traceback
        traceback.print_exc()
        return []

if __name__ == "__main__":
    # 测试单条数据
    test_single_data()
    
    # 测试多条数据
    test_multiple_data()