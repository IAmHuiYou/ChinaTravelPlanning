import sys
import os
import time
import argparse
import json
import traceback
from .tpc_llm import TPCLLM
from ..base import AbstractAgent, BaseAgent
from .parser import Parser
from .UserPreferences import UserPreferences
from .transport_selector import TransportSelector
from .day_plan import DayPlanner
from ...environment.world_env import WorldEnv

class TPCAgent(BaseAgent):
    def __init__(self, **kwargs):
        super().__init__(name="TPC", **kwargs)
        self.llm = TPCLLM()
        self.parser = Parser(llm=self.llm)
        self.transport_selector = TransportSelector()
        self.env = WorldEnv()
        # 初始化用户基本信息
        self.people_number = None
        self.start_city = None
        self.target_city = None
        self.days = None
        # 初始化用户偏好
        self.user_preferences = UserPreferences()
        # 初始化完整规划参数
        self.full_itinerary = {
            "people_number": None,
            "start_city": None,
            "target_city": None,
            "days": None,
            "itinerary": []
        }

    def run(self, query, prob_idx, oralce_translation=False):
        try:
            self.reset_clock()
            
            # 1. 数据预处理和用户偏好处理（由parser模块完成）
            print(f"[TPC_AGENT][INFO] 开始解析用户输入: {query}")
            self.parser.parse(query, self.user_preferences, self, self.full_itinerary)
            print(f"[TPC_AGENT][INFO] 解析完成")
            
            # 清洗用户偏好数据
            print(f"[TPC_AGENT][INFO] 开始清洗用户偏好数据")
            self.user_preferences.clean_preference_values()
            print(f"[TPC_AGENT][INFO] 用户偏好数据清洗完成")

            # 确保基本信息已正确设置（从full_itinerary中获取，避免重复设置）
            self.people_number = self.full_itinerary["people_number"]
            self.start_city = self.full_itinerary["start_city"]
            self.target_city = self.full_itinerary["target_city"]
            self.days = self.full_itinerary["days"]
            
            # 在基础属性初始化后再创建day_planner，确保能获取到正确的用户信息
            if hasattr(self, 'day_planner'):
                # 如果day_planner已存在，更新其属性
                self.day_planner._update_from_tpca(self)
            else:
                # 否则创建新的day_planner
                self.day_planner = DayPlanner(self)
            
            print(f"[TPC_AGENT][INFO] 基本信息: 人数={self.people_number}, 出发地={self.start_city}, 目的地={self.target_city}, 天数={self.days}")

            # 清空之前的行程
            self.full_itinerary["itinerary"] = []
            
            # 检查基本信息是否完整
            if not all([self.people_number, self.start_city, self.target_city, self.days]):
                raise ValueError("用户输入信息不完整，请确保包含人数、出发地、目的地和天数")

            # 特殊处理：如果只有一天的行程
            if self.days == 1:
                print("[TPC_AGENT][INFO] 检测到单日行程，使用专用规划方法")
                day_plan = self.day_planner.only_one_day(self.full_itinerary, self.user_preferences)
                # 确保返回的是字典对象而不是布尔值
                if day_plan and isinstance(day_plan, dict):
                    self.full_itinerary['itinerary'].append(day_plan)
                    # 过滤掉可能的非字典元素后再排序
                    dict_items = [item for item in self.full_itinerary['itinerary'] if isinstance(item, dict)]
                    self.full_itinerary['itinerary'] = dict_items
                    self.full_itinerary['itinerary'].sort(key=lambda x: x['day'])
                print(f"[TPC_AGENT][INFO] 单日行程规划完成")
                return True, self.full_itinerary

            # 2. 选择最佳去程跨城交通
            print("[TPC_AGENT][INFO] 正在规划跨城交通...")
            best_outbound = self.transport_selector.select_best_transport(
                self.env, self.full_itinerary, self.user_preferences, direction='outbound')
            print(f"[TPC_AGENT][INFO] 跨城交通规划完成")

            # 3. 按天规划行程（调用day_plan模块）
            print("[TPC_AGENT][INFO] 正在规划每日行程...")
            accommodation_location = None  # 用于存储前一晚的住宿地点
            for day in range(1, self.days + 1):
                print(f"[TPC_AGENT][DEBUG] 开始规划第{day}天行程")
                if day == 1:
                    # 第一天：到达日
                    day_plan, accommodation_location = self.day_planner.plan_arrival_day(best_outbound, self.full_itinerary, self.user_preferences)
                    print(f"[TPC_AGENT][DEBUG] 第{day}结束位置： {accommodation_location}")
                    # 去程跨城交通信息在调用函数前已经添加到行程中了，这里只需要将当天的其他活动添加进去
                    if day_plan and isinstance(day_plan, dict) and 'activities' in day_plan:
                        # 查找第1天的行程并将活动添加进去
                        day_exists = False
                        for existing_day in self.full_itinerary['itinerary']:
                            if isinstance(existing_day, dict) and existing_day.get('day') == 1:
                                # 将当天活动添加到已存在的天中
                                existing_day['activities'].extend(day_plan['activities'])
                                day_exists = True
                                break
                        
                        # 如果天不存在，则添加新天
                        if not day_exists:
                            self.full_itinerary['itinerary'].append(day_plan)
                    print(f"[TPC_AGENT][DEBUG] 第{day}天规划完成")
                elif day == self.days:
                    # 最后一天：离开日
                    day_plan = self.day_planner.plan_return_day(None, self.full_itinerary, self.user_preferences, arrival_position=accommodation_location)
                    # 对于最后一天，检查是否已存在该天的行程
                    if day_plan and isinstance(day_plan, dict):
                        day_exists = False
                        for existing_day in self.full_itinerary['itinerary']:
                            if isinstance(existing_day, dict) and existing_day.get('day') == day:
                                # 将活动添加到已存在的天中
                                if 'activities' in day_plan:
                                    existing_day['activities'].extend(day_plan['activities'])
                                day_exists = True
                                break
                        
                        # 如果天不存在，则添加新天
                        if not day_exists:
                            self.full_itinerary['itinerary'].append(day_plan)
                    print(f"[TPC_AGENT][DEBUG] 第{day}天规划完成")

                else:
                    print(f"[TPC_AGENT][DEBUG] 第{day}天开始位置： {accommodation_location}")
                    # 中间天：完整一天
                    day_plan, accommodation_location = self.day_planner.plan_full_day(day, self.full_itinerary, self.user_preferences, arrival_position=accommodation_location)
                    # 对于中间天数，直接添加到行程中
                    if day_plan and isinstance(day_plan, dict):
                        self.full_itinerary['itinerary'].append(day_plan)
                    print(f"[TPC_AGENT][DEBUG] 第{day}天规划完成")
                
            # 按天数排序，但先过滤掉非字典元素
            dict_items = [item for item in self.full_itinerary['itinerary'] if isinstance(item, dict)]
            self.full_itinerary['itinerary'] = dict_items
            self.full_itinerary['itinerary'].sort(key=lambda x: x['day'])
            print(f"[TPC_AGENT][INFO] 所有天数行程规划完成，共{len(self.full_itinerary['itinerary'])}天")
            return True, self.full_itinerary
            
        except Exception as e:
            print(f"[TPC_AGENT][ERROR] 运行过程中发生错误: {str(e)}")
            print(f"[TPC_AGENT][ERROR] 错误详情:")
            traceback.print_exc()
            return False, {"error": str(e), "traceback": traceback.format_exc()}