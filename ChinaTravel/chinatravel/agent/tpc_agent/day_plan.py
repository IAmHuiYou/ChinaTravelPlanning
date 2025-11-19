from .plan_attraction import AttractionPlanner
from .constraint_checker import ConstraintChecker
from .plan_accommodation import AccommodationPlanner
from .plan_meal import MealPlanner
from .budget_planner import BudgetPlanner
from .tools.time import TimeTools

class DayPlanner:
    """
    日行程规划器
    负责规划每日的详细行程，包括到达日、完整日和离开日
    """


    def __init__(self, tpc_agent):
        """
        初始化日行程规划器
        
        Args:
            tpc_agent (TPCAgent): TPC Agent实例
        """
        self.tpc_agent = tpc_agent
        self.constraint_checker = ConstraintChecker(tpc_agent)
        self.attraction_planner = AttractionPlanner(self)
        self.accommodation_planner = AccommodationPlanner(self)
        self.meal_planner = MealPlanner(self)
        # 从tpc_agent获取必要的属性
        self.people_num = tpc_agent.people_number
        self.days = tpc_agent.days
        
    def _update_from_tpca(self, tpc_agent):
        """
        从tpc_agent更新属性
        """
        self.people_num = tpc_agent.people_number
        self.days = tpc_agent.days

    def plan_arrival_day(self, intercity_transport, full_itinerary, user_preferences):
        """
        第一天算法入口
        
        Args:
            intercity_transport (dict): 跨城交通信息，包含到达时间等字段
            full_itinerary (dict): 完整行程参数
            user_preferences (UserPreferences): 用户偏好设置
            
        Returns:
            tuple: (规划好的第一天行程, 住宿地点)
        """
        # print("[TPC_AGENT][DEBUG] 开始规划第一天行程")
        
        # 初始化午餐和晚餐安排状态
        lunch_scheduled = 0  # 0表示未安排，1表示已安排
        dinner_scheduled = 0  # 0表示未安排，1表示已安排
        
        # 检查跨城交通信息是否为空
        if intercity_transport is None:
            # 如果没有跨城交通信息，创建一个空的行程
            day_plan = {
                "day": 1,
                "activities": []
            }
            return day_plan, None
            
        # 获取到达时间
        arrival_time = intercity_transport['ArrivalTime']
        # print(f"[TPC_AGENT][DEBUG] 到达时间: {arrival_time}")
        
        # 初始化预算规划器
        budget_planner = BudgetPlanner(user_preferences, self.people_num)
        
        # 初始化当天行程
        day_plan = {
            "day": 1,
            "activities": []
        }
        
        # 获取目标城市和到达信息
        target_city = full_itinerary.get('target_city')
        arrival_position = intercity_transport.get('To', target_city)
        
        # 添加跨城交通到行程中
        transport_activity = self._create_intercity_transport_activity(intercity_transport)
        # 将position字段修改为与end字段相同的数据
        transport_activity["position"] = transport_activity["end"]
        # 添加空的transport字段
        transport_activity["transports"] = []
        day_plan["activities"].append(transport_activity)
        
        # 当前位置初始化为到达位置
        current_location = arrival_position
        current_time = arrival_time
        
        # 根据到达时间判断从哪个活动开始规划
        if current_time < "07:30":
            # 当前时间早于07:30，跳过凌晨活动，从07:30开始规划早餐
            current_time = "07:30"
            breakfast_start_time = current_time
            breakfast_end_time = "08:00"
            breakfast = self.meal_planner.plan_meal(
                'breakfast', breakfast_start_time, breakfast_end_time, current_location,
                user_preferences, budget_planner, full_itinerary)
            if breakfast:
                day_plan["activities"].append(breakfast)
                current_location = breakfast["position"]
                current_time = breakfast["end_time"]
            
            # 继续规划上午景点，直到距离12点不足1小时
            while current_time < "11:00":  # 确保至少有1小时用于景点
                attraction_start_time = current_time
                attraction_end_time = "12:00"
                # 计算可用时间
                from .tools.time import TimeTools
                time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                if time_diff >= 1.0:  # 至少有1小时时间
                    attraction = self.attraction_planner.plan_attraction(
                        attraction_start_time, current_location, time_diff, attraction_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if attraction:
                        day_plan["activities"].append(attraction)
                        current_location = attraction["position"]
                        current_time = attraction["end_time"]
                    else:
                        # 如果无法规划景点，则退出循环
                        break
                else:
                    # 如果时间不足，则退出循环
                    break
            
            # 继续规划午餐 (在规定时间范围内)
            if current_time < "14:00":
                lunch_start_time = max(current_time, "11:00")
                lunch_end_time = "14:00"
                lunch = self.meal_planner.plan_meal(
                    'lunch', lunch_start_time, lunch_end_time, current_location,
                    user_preferences, budget_planner, full_itinerary)
                if lunch:
                    day_plan["activities"].append(lunch)
                    current_location = lunch["position"]
                    current_time = lunch["end_time"]
                    lunch_scheduled = 1  # 标记午餐已安排
            
            # 继续规划下午景点，直到距离17点不足1小时
            while current_time < "16:00":  # 确保至少有1小时用于景点
                attraction_start_time = current_time
                attraction_end_time = "17:00"
                # 计算可用时间
                from .tools.time import TimeTools
                time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                if time_diff >= 1.0:  # 至少有1小时时间
                    attraction = self.attraction_planner.plan_attraction(
                        attraction_start_time, current_location, time_diff, attraction_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if attraction:
                        day_plan["activities"].append(attraction)
                        current_location = attraction["position"]
                        current_time = attraction["end_time"]
                    else:
                        # 如果无法规划景点，则退出循环
                        break
                else:
                    # 如果时间不足，则退出循环
                    break
            
            # 继续规划晚餐 (在规定时间范围内)
            if current_time < "20:00":
                dinner_start_time = max(current_time, "17:00")
                dinner_end_time = "20:00"
                dinner = self.meal_planner.plan_meal(
                    'dinner', dinner_start_time, dinner_end_time, current_location,
                    user_preferences, budget_planner, full_itinerary)
                if dinner:
                    day_plan["activities"].append(dinner)
                    current_location = dinner["position"]
                    current_time = dinner["end_time"]
                    print(f"[TPC_AGENT][DEBUG] 晚餐规划完成，当前位置: {current_location}, 当前时间: {current_time}")
                    dinner_scheduled = 1  # 标记晚餐已安排
            
            # 规划住宿
            check_in_time = current_time
                
            accommodation = self.accommodation_planner.plan_accommodation(
                check_in_time, current_location, user_preferences, budget_planner, full_itinerary)
            if accommodation:
                day_plan["activities"].append(accommodation)
                accommodation_position = accommodation.get("position")
                
        elif current_time < "11:00":
            # 当前时间在8:30-11:00，规划最多两个景点
            if current_time < "12:00":
                morning_start_time = current_time
                morning_end_time = "12:00"
                # 计算可用时间
                from .tools.time import TimeTools
                time_diff = TimeTools().time_diff(morning_start_time, morning_end_time)
                if time_diff > 1.0:  # 至少有1小时时间
                    # 规划第一个景点
                    first_attraction = self.attraction_planner.plan_attraction(
                        morning_start_time, current_location, 1.0, morning_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if first_attraction:
                        day_plan["activities"].append(first_attraction)
                        current_location = first_attraction["position"]
                        current_time = first_attraction["end_time"]
                        
                        # 规划第二个景点
                        second_start_time = TimeTools().add_time(current_time, 0.5)  # 第一个景点结束后30分钟
                        print(f"[TPC_AGENT][DEBUG] 当前时间: {current_time}, 第二个景点计划开始时间: {second_start_time}")
                        time_diff = TimeTools().time_diff(second_start_time, morning_end_time)
                        print(f"[TPC_AGENT][DEBUG] 可用时间: {time_diff} 小时")
                        if time_diff > 1.0:  # 至少有1小时时间
                            second_attraction = self.attraction_planner.plan_attraction(
                                second_start_time, current_location, 1.0, morning_end_time,
                                user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                            if second_attraction:
                                day_plan["activities"].append(second_attraction)
                                current_location = second_attraction["position"]
                                current_time = second_attraction["end_time"]
                        else:
                            print(f"[TPC_AGENT][DEBUG] 时间不足，跳过规划第二个景点。当前时间: {current_time}, 可用时间: {time_diff} 小时, 需要至少1小时")
            
             # 继续规划午餐 (在规定时间范围内)
            if current_time < "14:00":
                lunch_start_time = max(current_time, "11:00")
                lunch_end_time = "14:00"
                lunch = self.meal_planner.plan_meal(
                    'lunch', lunch_start_time, lunch_end_time, current_location,
                    user_preferences, budget_planner, full_itinerary)
                if lunch:
                    day_plan["activities"].append(lunch)
                    current_location = lunch["position"]
                    current_time = lunch["end_time"]
                    lunch_scheduled = 1  # 标记午餐已安排
            
            # 继续规划下午景点
            while current_time < "17:00":
                attraction_start_time = current_time
                attraction_end_time = "17:00"
                # 计算可用时间
                from .tools.time import TimeTools
                time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                if time_diff > 1.0:  # 至少有1小时时间
                    attraction = self.attraction_planner.plan_attraction(
                        attraction_start_time, current_location, time_diff, attraction_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if attraction:
                        day_plan["activities"].append(attraction)
                        current_location = attraction["position"]
                        current_time = attraction["end_time"]
                    else:
                        # 如果无法规划景点，则退出循环
                        break
                else:
                    # 如果时间不足，则退出循环
                    break
            
            # 继续规划晚餐 (在规定时间范围内)
            if current_time < "20:00":
                dinner_start_time = max(current_time, "17:00")
                dinner_end_time = "20:00"
                dinner = self.meal_planner.plan_meal(
                    'dinner', dinner_start_time, dinner_end_time, current_location,
                    user_preferences, budget_planner, full_itinerary)
                if dinner:
                    day_plan["activities"].append(dinner)
                    current_location = dinner["position"]
                    current_time = dinner["end_time"]
                    dinner_scheduled = 1  # 标记晚餐已安排
            
            # 继续规划晚间景点
            while current_time < "21:00":
                attraction_start_time = current_time
                attraction_end_time = "21:00"
                # 计算可用时间
                from .tools.time import TimeTools
                time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                if time_diff > 1.0:  # 至少有1小时时间
                    attraction = self.attraction_planner.plan_attraction(
                        attraction_start_time, current_location, time_diff, attraction_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if attraction:
                        day_plan["activities"].append(attraction)
                        current_location = attraction["position"]
                        current_time = attraction["end_time"]
                    else:
                        # 如果无法规划景点，则退出循环
                        break
                else:
                    # 如果时间不足，则退出循环
                    break
            
            # 规划住宿
            check_in_time = current_time
            print("正在规划住宿1")
            print(f"[DEBUG] 住宿规划参数详情:")
            print(f"  check_in_time: {check_in_time}")
            print(f"  current_location: {current_location}")

                
            accommodation = self.accommodation_planner.plan_accommodation(
                check_in_time, current_location, user_preferences, budget_planner, full_itinerary)
            if accommodation:
                day_plan["activities"].append(accommodation)
                accommodation_position = accommodation.get("position")
                
        elif current_time < "16:30":
            lunch_scheduled=1
            # 当前时间在13:30-16:30，规划景点
            while current_time < "18:00":
                attraction_start_time = current_time
                attraction_end_time = "18:00"
                # 计算可用时间
                from .tools.time import TimeTools
                time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                if time_diff > 1.0:  # 至少有1小时时间
                    attraction = self.attraction_planner.plan_attraction(
                        attraction_start_time, current_location, time_diff, attraction_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if attraction:
                        day_plan["activities"].append(attraction)
                        current_location = attraction["position"]
                        current_time = attraction["end_time"]
                    else:
                        # 如果无法规划景点，则退出循环
                        break
                else:
                    # 如果时间不足，则退出循环
                    break
            
            # 继续规划晚餐 (在规定时间范围内)
            if current_time < "20:00":
                dinner_start_time = max(current_time, "17:00")
                dinner_end_time = "20:00"
                dinner = self.meal_planner.plan_meal(
                    'dinner', dinner_start_time, dinner_end_time, current_location,
                    user_preferences, budget_planner, full_itinerary)
                if dinner:
                    day_plan["activities"].append(dinner)
                    current_location = dinner["position"]
                    current_time = dinner["end_time"]
                    dinner_scheduled = 1  # 标记晚餐已安排
            
            # 继续规划晚间景点
            while current_time < "21:00":
                attraction_start_time = current_time
                attraction_end_time = "21:00"
                # 计算可用时间
                from .tools.time import TimeTools
                time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                if time_diff > 1.0:  # 至少有1小时时间
                    attraction = self.attraction_planner.plan_attraction(
                        attraction_start_time, current_location, time_diff, attraction_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if attraction:
                        day_plan["activities"].append(attraction)
                        current_location = attraction["position"]
                        current_time = attraction["end_time"]
                    else:
                        # 如果无法规划景点，则退出循环
                        break
                else:
                    # 如果时间不足，则退出循环
                    break
            
            # 规划住宿
            print("正在规划住宿2")

            check_in_time = current_time
            print(f"[DEBUG] 住宿规划参数详情:")
            print(f"  check_in_time: {check_in_time}")
            print(f"  current_location: {current_location}")
            accommodation = self.accommodation_planner.plan_accommodation(
                check_in_time, current_location, user_preferences, budget_planner, full_itinerary)
            if accommodation:
                day_plan["activities"].append(accommodation)
                current_location = accommodation["position"]
                accommodation_position = accommodation.get("position")
                
        elif current_time < "19:30":
            # 当前时间在16:30-19:30，规划晚餐 (在规定时间范围内)
            lunch_scheduled=1
            dinner_start_time = max(current_time, "17:00")
            dinner_end_time = "20:00"
            dinner = self.meal_planner.plan_meal(
                'dinner', dinner_start_time, dinner_end_time, current_location,
                user_preferences, budget_planner, full_itinerary)
            if dinner:
                day_plan["activities"].append(dinner)
                current_location = dinner["position"]
                current_time = dinner["end_time"]
                dinner_scheduled = 1  # 标记晚餐已安排
            
            # 继续规划晚间景点
            while current_time < "21:00":
                attraction_start_time = current_time
                attraction_end_time = "21:00"
                # 计算可用时间
                from .tools.time import TimeTools
                time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                if time_diff > 1.0:  # 至少有1小时时间
                    attraction = self.attraction_planner.plan_attraction(
                        attraction_start_time, current_location, time_diff, attraction_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if attraction:
                        day_plan["activities"].append(attraction)
                        current_location = attraction["position"]
                        current_time = attraction["end_time"]
                    else:
                        # 如果无法规划景点，则退出循环
                        break
                else:
                    # 如果时间不足，则退出循环
                    break
            
            # 规划住宿
            check_in_time = current_time
            print("正在规划住宿3")
            print(f"[DEBUG] 住宿规划参数详情:")
            print(f"  check_in_time: {check_in_time}")
            print(f"  current_location: {current_location}")


                
            accommodation = self.accommodation_planner.plan_accommodation(
                check_in_time, current_location, user_preferences, budget_planner, full_itinerary)
            if accommodation:
                day_plan["activities"].append(accommodation)
                accommodation_position = accommodation.get("position")
                
        elif current_time < "21:00":
            lunch_scheduled=1
            dinner_scheduled=1
            # 当前时间在19:30-21:00，规划景点
            while current_time < "21:00":
                attraction_start_time = current_time
                attraction_end_time = "21:00"
                # 计算可用时间
                from .tools.time import TimeTools
                time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                if time_diff > 1.0:  # 至少有1小时时间
                    attraction = self.attraction_planner.plan_attraction(
                        attraction_start_time, current_location, time_diff, attraction_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if attraction:
                        day_plan["activities"].append(attraction)
                        current_location = attraction["position"]
                        current_time = attraction["end_time"]
                    else:
                        # 如果无法规划景点，则退出循环
                        break
                else:
                    # 如果时间不足，则退出循环
                    break
            
            # 规划住宿
            check_in_time = current_time
            print("正在规划住宿4")
            print(f"[DEBUG] 住宿规划参数详情:")
            print(f"  check_in_time: {check_in_time}")
            print(f"  current_location: {current_location}")

            accommodation = self.accommodation_planner.plan_accommodation(
                check_in_time, current_location, user_preferences, budget_planner, full_itinerary)
            if accommodation:
                day_plan["activities"].append(accommodation)
                accommodation_position = accommodation.get("position")
                
        else:
            # 当前时间在21:00之后，直接规划住宿
            check_in_time = current_time
            print("正在规划住宿5")
            print(f"[DEBUG] 住宿规划参数详情:")
            print(f"  check_in_time: {check_in_time}")
            print(f"  current_location: {current_location}")

            accommodation = self.accommodation_planner.plan_accommodation(
                check_in_time, current_location, user_preferences, budget_planner, full_itinerary)
            if accommodation:
                day_plan["activities"].append(accommodation)
                accommodation_position = accommodation.get("position")
        
        # 返回行程和住宿地点
        accommodation_position = None
        for activity in day_plan["activities"]:
            if activity.get("type") == "accommodation":
                accommodation_position = activity.get("position")
                break
        
        return day_plan, accommodation_position


    def plan_full_day(self, day_number, full_itinerary, user_preferences, arrival_time=None, arrival_position=None):
        """
        规划完整的一天行程
        
        Args:
            day_number (int): 第几天
            full_itinerary (dict): 完整行程参数
            user_preferences (UserPreferences): 用户偏好设置
            arrival_time (str): 到达时间（可选）
            arrival_position (str): 到达位置（可选）
            
        Returns:
            tuple: (规划好的当天行程, 住宿地点)
        """
        # print(f"[TPC_AGENT][DEBUG] 规划第{day_number}天完整行程")
        
        # 初始化午餐和晚餐安排状态
        lunch_scheduled = 0  # 0表示未安排，1表示已安排
        dinner_scheduled = 0  # 0表示未安排，1表示已安排
        
        # 初始化预算规划器
        budget_planner = BudgetPlanner(user_preferences, self.people_num)
        
        # 初始化当天行程
        day_plan = {
            "day": day_number,
            "activities": []
        }
        
        target_city = full_itinerary.get('target_city')
        # 获取天数
        days = full_itinerary.get('days', self.days)
        
        # 如果是第二天及以后，从前一天的住宿获取当前位置
        if day_number > 1:
            if arrival_position:
                current_location = arrival_position
            else:
                # 回退到目标城市
                    current_location = target_city  # 回退到目标城市
        elif arrival_position:
            # 如果提供了到达位置，则使用到达位置
            current_location = arrival_position
        else:
            current_location = target_city  # 当前位置初始化为目标城市
        print(f"[TPC_AGENT][DEBUG] 第{day_number}天起始位置: {current_location}")
        # 确定开始时间
        if arrival_time:
            current_time = arrival_time
        else:
            current_time = "07:00"  # 默认从早上8点开始
        
        # 全日规划按照固定时间顺序进行，从早餐开始
        
        # 规划早餐 (07:00-08:00)
        breakfast_start_time = "07:00"
        breakfast_end_time = "08:00"
        breakfast = self.meal_planner.plan_meal(
            'breakfast', breakfast_start_time, breakfast_end_time, current_location,
            user_preferences, budget_planner, full_itinerary)
        if breakfast:
            day_plan["activities"].append(breakfast)
            current_location = breakfast["position"]
            current_time = breakfast["end_time"]
        
        # 规划上午景点，直到距离12点不足1小时
        while current_time < "11:00":  # 确保至少有1小时用于景点
            attraction_start_time = current_time
            attraction_end_time = "12:00"
            # 计算可用时间
            from .tools.time import TimeTools
            time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
            if time_diff >= 1.0:  # 至少有1小时时间
                attraction = self.attraction_planner.plan_attraction(
                    attraction_start_time, current_location, time_diff, attraction_end_time,
                    user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                if attraction:
                    day_plan["activities"].append(attraction)
                    current_location = attraction["position"]
                    current_time = attraction["end_time"]
                else:
                    # 如果无法规划景点，则退出循环
                    break
            else:
                # 如果时间不足，则退出循环
                break
        
        # 规划午餐 (当前时间到13:30之间)
        if current_time < "13:30":
            lunch_start_time = current_time
            lunch_end_time = "13:30"
            lunch = self.meal_planner.plan_meal(
                'lunch', lunch_start_time, lunch_end_time, current_location,
                user_preferences, budget_planner, full_itinerary)
            if lunch:
                day_plan["activities"].append(lunch)
                current_location = lunch["position"]
                current_time = lunch["end_time"]
                lunch_scheduled = 1  # 标记午餐已安排
        
        # 规划下午景点，直到距离17点不足1小时
        while current_time < "16:30":  # 确保至少有1小时用于景点
            attraction_start_time = current_time
            attraction_end_time = "17:30"
            # 计算可用时间
            from .tools.time import TimeTools
            time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
            if time_diff >= 1.0:  # 至少有1小时时间
                attraction = self.attraction_planner.plan_attraction(
                    attraction_start_time, current_location, time_diff, attraction_end_time,
                    user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                if attraction:
                    day_plan["activities"].append(attraction)
                    current_location = attraction["position"]
                    current_time = attraction["end_time"]
                else:
                    # 如果无法规划景点，则退出循环
                    break
            else:
                # 如果时间不足，则退出循环
                break
        
        # 规划晚餐 (当前时间到19:30之间)
        if current_time < "19:30":
            dinner_start_time = current_time
            dinner_end_time = "19:55"
            dinner = self.meal_planner.plan_meal(
                'dinner', dinner_start_time, dinner_end_time, current_location,
                user_preferences, budget_planner, full_itinerary)
            if dinner:
                day_plan["activities"].append(dinner)
                current_location = dinner["position"]
                current_time = dinner["end_time"]
                dinner_scheduled = 1  # 标记晚餐已安排
        
        # 规划晚间景点，直到距离21点不足1小时
        while current_time < "20:00":  # 确保至少有1小时用于景点
            attraction_start_time = current_time
            attraction_end_time = "21:00"
            # 计算可用时间
            from .tools.time import TimeTools
            time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
            if time_diff >= 1.0:  # 至少有1小时时间
                attraction = self.attraction_planner.plan_attraction(
                    attraction_start_time, current_location, time_diff, attraction_end_time,
                    user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                if attraction:
                    day_plan["activities"].append(attraction)
                    current_location = attraction["position"]
                    current_time = attraction["end_time"]
                else:
                    # 如果无法规划景点，则退出循环
                    break
            else:
                # 如果时间不足，则退出循环
                break
    
        # 如果是最后一天，则不安排住宿
        if day_number == days:
            # print(f"[TPC_AGENT][DEBUG] 第{day_number}天是最后一天，不安排住宿")
            return day_plan, None
    
        # 规划住宿
        check_in_time = current_time
        print("正在规划住宿6")
        print(f"[DEBUG] 住宿规划参数详情:")
        print(f"  check_in_time: {check_in_time}")
        print(f"  current_location: {current_location}")

        accommodation = self.accommodation_planner.plan_accommodation(
            check_in_time, current_location, user_preferences, budget_planner, full_itinerary)
        if accommodation:
            day_plan["activities"].append(accommodation)
            accommodation_position = accommodation.get("position")
        else:
            accommodation_position = None
    
        return day_plan, accommodation_position

    def plan_return_day(self, unused_param, full_itinerary, user_preferences, arrival_position=None):
        """
        规划返程行程
        
        Args:
            unused_param: 未使用的参数，为了与调用接口保持一致
            full_itinerary (dict): 完整行程参数
            user_preferences (UserPreferences): 用户偏好设置
            arrival_position (str): 前一天住宿地点（可选）
            
        Returns:
            dict: 规划好的返程行程
        """
        # print(f"[TPC_AGENT][DEBUG] 规划返程行程")
        
        # 初始化午餐和晚餐安排状态
        lunch_scheduled = 0  # 0表示未安排，1表示已安排
        dinner_scheduled = 0  # 0表示未安排，1表示已安排
        
        # 初始化预算规划器
        budget_planner = BudgetPlanner(user_preferences, self.people_num)
        
        # 查找最佳返程交通选项
        transport_selector = self.tpc_agent.transport_selector
        best_return = transport_selector.select_best_transport(
            self.tpc_agent.env, full_itinerary, user_preferences, direction='return')
        if not best_return:
            day_plan = {
                "day": full_itinerary.get('days', self.days),
                "activities": []
            }
            print("[TPC_AGENT][DEBUG] 未找到返程交通选项，创建空的行程")
            return day_plan
        
        # 获取出发时间
        departure_time = best_return['BeginTime']
        #print(f"[TPC_AGENT][DEBUG] 返程出发时间: {departure_time}")
        target_city = full_itinerary.get('target_city')
        current_location = target_city  # 当前位置初始化为目标城市
        
        # 获取天数
        days = full_itinerary.get('days', self.days)
        
        # 初始化当天行程
        day_plan = {
            "day": days,
            "activities": []
        }
        #print(f"[TPC_AGENT][DEBUG] 初始化第{days}天行程")

         # 查找前一晚的住宿信息以获取当前位置
        if arrival_position:
            current_location = arrival_position
        elif days and days > 1:
            pass
            # 不再使用 _find_accommodation_from_previous_day 函数
        
        # 如果出发时间早于8点，直接规划前往机场或高铁站的市内交通
        if departure_time < "08:00":
            #print(f"[TPC_AGENT][DEBUG] 出发时间早于8点 ({departure_time})，直接规划前往机场或高铁站的市内交通")
            
            # 规划前往机场或高铁站的交通
            intercity_from = best_return.get("From")
            if not intercity_from:
                intercity_from = best_return.get("start")
            #print(f"[TPC_AGENT][DEBUG] 规划前往机场或高铁站的交通: 从 {current_location} 到 {intercity_from}, best_return: {best_return}")
            if current_location != intercity_from:
              #  print(f"[TPC_AGENT][DEBUG] 需要规划市内交通: 从 {current_location} 到 {intercity_from}")
                # 使用市内交通规划器计算交通方式
                from .plan_city_transport import CityTransportPlanner
                city_transport_planner = CityTransportPlanner(self)
                
                # 计算必须在出发前2小时到达机场/高铁站
                required_arrival_time = TimeTools().add_time(departure_time, -2.0)
                
                best_transport = city_transport_planner.plan_transport(
                    self.tpc_agent.env,
                    target_city,
                    current_location,
                    intercity_from,  # 前往出发点（机场或高铁站）
                    required_arrival_time,  # 必须在这个时间前到达
                    user_preferences
                )
               # print(f"[TPC_AGENT][DEBUG] 市内交通规划结果: {best_transport}")
                
                # 将市内交通作为跨城交通的transport字段
                transport_items = []
                if best_transport and 'transports' in best_transport:
                    # 多段交通信息
                    for transport in best_transport['transports']:
                        transport_item = {
                            "start": transport['start'],
                            "end": transport['end'],
                            "mode": transport['mode'],
                            "start_time": transport['start_time'],
                            "end_time": transport['end_time'],
                            "price": transport.get('price', transport['cost'] / transport.get('tickets', 1)),
                            "cost": transport['cost'],
                            "distance": transport['distance'],
                            "tickets": transport.get('tickets', 1)
                        }
                        transport_items.append(transport_item)
                elif best_transport and 'mode' in best_transport:
                    # 单段交通信息
                    transport_item = {
                        "start": best_transport['start'],
                        "end": best_transport['end'],
                        "mode": best_transport['mode'],
                        "start_time": best_transport['start_time'],
                        "end_time": best_transport['end_time'],
                        "price": best_transport.get('price', best_transport['cost'] / best_transport.get('tickets', 1)),
                        "cost": best_transport['cost'],
                        "distance": best_transport['distance'],
                        "tickets": best_transport.get('tickets', 1)
                    }
                    transport_items.append(transport_item)
                
                # 添加返程跨城交通到行程中（早间出发情况）
                if best_return:
                    if best_return.get('type') == 'airplane':
                        # 飞机跨城交通
                        transport_activity = {
                            "type": "airplane",
                            "start_time": best_return['BeginTime'],
                            "end_time": best_return['ArrivalTime'],
                            "cost": best_return['Cost'],
                            "price": best_return['Cost'],
                            "position": best_return['From'],  # 只包含出发地，不包含目的地
                            "FlightID": best_return['FlightID'],
                            "start": best_return['From'],
                            "end": best_return['To'],
                            "transports": transport_items,
                            "tickets": full_itinerary.get('people_number', 1)
                        }
                        day_plan["activities"].append(transport_activity)
                    elif best_return.get('type') == 'train':
                        # 火车跨城交通
                        transport_activity = {
                            "type": "train",
                            "start_time": best_return['BeginTime'],
                            "end_time": best_return['ArrivalTime'],
                            "cost": best_return['Cost'],
                            "price": best_return['Cost'],
                            "position": best_return['From'],  # 只包含出发地，不包含目的地
                            "TrainID": best_return['TrainID'],
                            "start": best_return['From'],
                            "end": best_return['To'],
                            "transports": transport_items,
                            "tickets": full_itinerary.get('people_number', 1)
                        }
                        day_plan["activities"].append(transport_activity)
                return day_plan

            
        # 如果出发时间在上午 (早于12:00)
        if departure_time < "12:00":
            # 规划一个简短的上午景点 (09:30到出发前2小时)
            attraction_start_time = "09:30"
            attraction_end_time = TimeTools().add_time(departure_time, -2.0)  # 出发前2小时
            if attraction_end_time > attraction_start_time:
                time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                if time_diff > 0:
                    morning_attraction = self.attraction_planner.plan_attraction(
                        attraction_start_time, current_location, time_diff, attraction_end_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if morning_attraction:
                        day_plan["activities"].append(morning_attraction)
                        current_location = morning_attraction["position"]
                        print(f"[TPC_AGENT][DEBUG] 添加上午景点活动，当前位置: {current_location}")
        else:
            # 规划上午景点 (09:30-12:00)
            morning_start_time = "09:30"
            morning_end_time = "12:00"
            morning_attraction = self.attraction_planner.plan_attraction(
                morning_start_time, current_location, 2.5, morning_end_time,
                user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
            if morning_attraction:
                day_plan["activities"].append(morning_attraction)
                current_location = morning_attraction["position"]
                print(f"[TPC_AGENT][DEBUG] 添加上午景点活动，当前位置: {current_location}")
            
            # 如果出发时间在下午
            if "12:00" <= departure_time < "18:00":
                # 规划午餐 (12:30-13:30)
                lunch_start_time = "12:30"
                lunch_end_time = "13:30"
                lunch = self.meal_planner.plan_meal(
                    'lunch', lunch_start_time, lunch_end_time, current_location,
                    user_preferences, budget_planner, full_itinerary)
                if lunch:
                    day_plan["activities"].append(lunch)
                    current_location = lunch["position"]
                    print(f"[TPC_AGENT][DEBUG] 添加午餐活动，当前位置: {current_location}")
                    lunch_scheduled = 1  # 标记午餐已安排
                
                # 规划一个简短的下午景点 (14:00到出发前2小时)
                attraction_start_time = "14:00"
                attraction_end_time = TimeTools().add_time(departure_time, -2.0)  # 出发前2小时
                if attraction_end_time > attraction_start_time:
                    time_diff = TimeTools().time_diff(attraction_start_time, attraction_end_time)
                    if time_diff > 0:
                        afternoon_attraction = self.attraction_planner.plan_attraction(
                            attraction_start_time, current_location, time_diff, attraction_end_time,
                            user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                        if afternoon_attraction:
                            day_plan["activities"].append(afternoon_attraction)
                            current_location = afternoon_attraction["position"]
                            print(f"[TPC_AGENT][DEBUG] 添加下午景点活动，当前位置: {current_location}")
            else:
                # 规划午餐 (12:30-13:30)
                lunch_start_time = "12:30"
                lunch_end_time = "13:30"
                print(f"[TPC_AGENT][DEBUG] 规划午餐，开始时间: {lunch_start_time}, 结束时间: {lunch_end_time}")
                lunch = self.meal_planner.plan_meal(
                    'lunch', lunch_start_time, lunch_end_time, current_location,
                    user_preferences, budget_planner, full_itinerary)
                if lunch:
                    day_plan["activities"].append(lunch)
                    current_location = lunch["position"]
                    print(f"[TPC_AGENT][DEBUG] 添加午餐活动，当前位置: {current_location}")
                    lunch_scheduled = 1  # 标记午餐已安排
                
                # 规划下午景点 (14:00-17:00)
                afternoon_start_time = "14:00"
                afternoon_end_time = "17:00"
                print(f"[TPC_AGENT][DEBUG] 规划下午景点，开始时间: {afternoon_start_time}, 结束时间: {afternoon_end_time}")
                afternoon_attraction = self.attraction_planner.plan_attraction(
                    afternoon_start_time, current_location, 3.0, afternoon_end_time,
                    user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                if afternoon_attraction:
                    day_plan["activities"].append(afternoon_attraction)
                    current_location = afternoon_attraction["position"]
                    current_time = afternoon_attraction["end_time"]
                    print(f"[TPC_AGENT][DEBUG] 下午景点规划完成，当前位置: {current_location}, 当前时间: {current_time}")
                
                # 规划晚餐 (18:00-出发前2小时)
                dinner_start_time = "18:00"
                dinner_end_time = TimeTools().add_time(departure_time, -2.0)  # 出发前2小时
                if dinner_end_time > dinner_start_time:
                    dinner = self.meal_planner.plan_meal(
                        'dinner', dinner_start_time, dinner_end_time, current_location,
                        user_preferences, budget_planner, full_itinerary)
                    if dinner:
                        day_plan["activities"].append(dinner)
                        current_location = dinner["position"]
                        print(f"[TPC_AGENT][DEBUG] 添加晚餐活动，当前位置: {current_location}")
                        dinner_scheduled = 1  # 标记晚餐已安排
        
        # 规划前往机场或高铁站的交通
        if best_return:  # 添加检查，确保best_return不为None
            intercity_from = best_return.get("From")
            if not intercity_from:
                intercity_from = best_return.get("start")
            print(f"[TPC_AGENT][DEBUG] 规划前往机场或高铁站的交通: 从 {current_location} 到 {intercity_from}, best_return: {best_return}")
            print(f"[TPC_AGENT][DEBUG] 比较current_location ({current_location}) != intercity_from ({intercity_from}): {current_location != intercity_from}")
            if current_location != intercity_from:
                print(f"[TPC_AGENT][DEBUG] 需要规划市内交通: 从 {current_location} 到 {intercity_from}")
                # 使用市内交通规划器计算交通方式
                from .plan_city_transport import CityTransportPlanner
                city_transport_planner = CityTransportPlanner(self)
                
                # 计算必须在出发前2小时到达机场/高铁站
                required_arrival_time = TimeTools().add_time(departure_time, -2.0)
                
                best_transport = city_transport_planner.plan_transport(
                    self.tpc_agent.env,
                    target_city,
                    current_location,
                    intercity_from,  # 前往出发点（机场或高铁站）
                    required_arrival_time,  # 必须在这个时间前到达
                    user_preferences
                )
                print(f"[TPC_AGENT][DEBUG] 市内交通规划结果: {best_transport}")
                
                # 将市内交通作为跨城交通的transport字段
                transport_items = []
                if best_transport and 'transports' in best_transport:
                    # 多段交通信息
                    for transport in best_transport['transports']:
                        transport_item = {
                            "start": transport['start'],
                            "end": transport['end'],
                            "mode": transport['mode'],
                            "start_time": transport['start_time'],
                            "end_time": transport['end_time'],
                            "price": transport.get('price', transport['cost'] / transport.get('tickets', 1)),
                            "cost": transport['cost'],
                            "distance": transport['distance']
                        }
                        # 根据交通方式设置相应的数量字段
                        if transport['mode'] == 'taxi':
                            transport_item["cars"] = transport.get('cars', 1)
                        elif transport['mode'] != 'walk':
                            transport_item["tickets"] = transport.get('tickets', 1)
                        transport_items.append(transport_item)
                elif best_transport and 'mode' in best_transport:
                    # 单段交通信息
                    transport_item = {
                        "start": best_transport['start'],
                        "end": best_transport['end'],
                        "mode": best_transport['mode'],
                        "start_time": best_transport['start_time'],
                        "end_time": best_transport['end_time'],
                        "price": best_transport.get('price', best_transport['cost'] / best_transport.get('tickets', 1)),
                        "cost": best_transport['cost'],
                        "distance": best_transport['distance']
                    }
                    # 根据交通方式设置相应的数量字段
                    if best_transport['mode'] == 'taxi':
                        transport_item["cars"] = best_transport.get('cars', 1)
                    elif best_transport['mode'] != 'walk':
                        transport_item["tickets"] = best_transport.get('tickets', 1)
                    transport_items.append(transport_item)
                
                # 添加返程跨城交通到行程中（正常出发情况）
                if best_return:
                    if best_return.get('type') == 'airplane':
                        # 飞机跨城交通
                        transport_activity = {
                            "type": "airplane",
                            "start_time": best_return['BeginTime'],
                            "end_time": best_return['ArrivalTime'],
                            "cost": best_return['cost'],
                            "price": best_return['PerPersonCost'] if 'PerPersonCost' in best_return else (best_return['cost']/full_itinerary.get('people_number', 1)),
                            "position": best_return['From'],  # 只包含出发地，不包含目的地
                            "FlightID": best_return['FlightID'],
                            "start": best_return['From'],
                            "end": best_return['To'],
                            "transports": transport_items,
                            "tickets": full_itinerary.get('people_number', 1)
                        }
                        day_plan["activities"].append(transport_activity)
                        print(f"[TPC_AGENT][DEBUG] 添加飞机交通: {transport_activity}")
                    elif best_return.get('type') == 'train':
                        # 火车跨城交通
                        transport_activity = {
                            "type": "train",
                            "start_time": best_return['BeginTime'],
                            "end_time": best_return['ArrivalTime'],
                            "cost": best_return['cost'],
                            "price": best_return['price'],
                            "position": best_return['From'],  # 只包含出发地，不包含目的地
                            "TrainID": best_return['TrainID'],
                            "start": best_return['From'],
                            "end": best_return['To'],
                            "transports": transport_items,
                            "tickets": full_itinerary.get('people_number', 1)
                        }
                        day_plan["activities"].append(transport_activity)
                        print(f"[TPC_AGENT][DEBUG] 添加火车交通: {transport_activity}")
        else:
            print("[TPC_AGENT][DEBUG] best_return为None，跳过规划前往机场或高铁站的交通")

        print(f"[TPC_AGENT][DEBUG] 第{days}天行程规划完成，活动数: {len(day_plan['activities'])}")
        print(f"[TPC_AGENT][DEBUG] 最终行程: {day_plan}")
        return day_plan

    def only_one_day(self, full_itinerary, user_preferences):
        """
        规划只有一天的行程
        
        1. 先获取当前的时间和位置
        2. 如果在早饭的点之前，先规划早饭
        3. 然后规划上午的两个景点（如果会错过午饭就只规划一个景点）
        4. 然后规划午饭
        5. 然后规划返程交通
        6. 根据返程交通的出发时间提前一个小时作为最迟出发时间，规划两个景点和晚餐，
           如果时间不足就依次放弃晚餐、一个景点、两个景点，直到时间够用来返程
        
        Args:
            full_itinerary (dict): 完整行程参数
            user_preferences (UserPreferences): 用户偏好设置
            
        Returns:
            dict: 规划好的当天行程
        """
        print("[TPC_AGENT][DEBUG] 开始规划单日行程")
        
        # 初始化午餐和晚餐安排状态
        lunch_scheduled = 0  # 0表示未安排，1表示已安排
        dinner_scheduled = 0  # 0表示未安排，1表示已安排
        
        # 初始化预算规划器
        budget_planner = BudgetPlanner(user_preferences, self.people_num)
        
        # 初始化当天行程
        day_plan = {
            "day": 1,
            "activities": []
        }
        
        target_city = full_itinerary.get('target_city')
        
        # 规划去程交通以获取到达位置和时间
        transport_selector = self.tpc_agent.transport_selector
        best_outbound = transport_selector.select_best_transport(
            self.tpc_agent.env, full_itinerary, user_preferences, direction='outbound')
        
        # 当前位置初始化为去程交通的到达位置（机场或火车站）
        if best_outbound and 'To' in best_outbound:
            current_location = best_outbound['To']
        else:
            current_location = target_city  # 回退到目标城市
            
        # 当前时间初始化为去程交通的到达时间
        if best_outbound and 'ArrivalTime' in best_outbound:
            current_time = best_outbound['ArrivalTime']
        else:
            current_time = "08:00"  # 回退到默认时间
        
        # 将去程交通添加到行程中
        if best_outbound:
            # 创建去程交通活动项
            outbound_activity = {
                "type": best_outbound['type'],
                "TrainID": best_outbound.get('TrainID'),
                "FlightID": best_outbound.get('FlightID'),
                "start": best_outbound.get('From') if 'From' in best_outbound else best_outbound.get('start'),
                "end": best_outbound.get('To') if 'To' in best_outbound else best_outbound.get('end'),
                "price": best_outbound.get('PerPersonCost') if 'PerPersonCost' in best_outbound else (best_outbound.get('cost')/full_itinerary.get('people_number', 1)),
                "tickets": full_itinerary.get('people_number', 1),
                "cost": best_outbound['cost'],
                "start_time": best_outbound['BeginTime'],
                "end_time": best_outbound['ArrivalTime'],
                "transports": [],
                "position": best_outbound.get('To') if 'To' in best_outbound else best_outbound.get('end')
            }
            # 移除None字段
            outbound_activity = {k: v for k, v in outbound_activity.items() if v is not None}
            day_plan["activities"].append(outbound_activity)
            
        print(f"[TPC_AGENT][DEBUG] 目标城市: {target_city}, 当前位置: {current_location}, 当前时间: {current_time}")
        
        # 1. 如果在早饭的点之前，先规划早饭
        if current_time < "09:00":
            print("[TPC_AGENT][DEBUG] 规划早餐")
            breakfast_start_time = current_time
            breakfast_end_time = TimeTools().add_time(breakfast_start_time, 1.0)  # 早餐约1小时
            breakfast = self.meal_planner.plan_meal(
                'breakfast', breakfast_start_time, breakfast_end_time, current_location,
                user_preferences, budget_planner, full_itinerary)
            if breakfast and isinstance(breakfast, dict):
                day_plan["activities"].append(breakfast)
                current_location = breakfast["position"]
                current_time = breakfast["end_time"]
                print(f"[TPC_AGENT][DEBUG] 早餐规划完成，当前位置: {current_location}, 当前时间: {current_time}")
            # 如果早餐规划失败，保持当前时间和位置不变
            else:
                print("[TPC_AGENT][DEBUG] 早餐规划失败，保持当前时间和位置不变")
                # current_location 和 current_time 保持原值


        # 2. 规划上午的两个景点（如果会错过午饭就只规划一个景点）
        print("[TPC_AGENT][DEBUG] 规划上午景点")
        morning_start_time = current_time  # 当前时间后30分钟
        morning_end_time = "12:00"  # 午饭前结束
        
        # 使用while循环规划上午景点直到午餐时间
        current_time = morning_start_time
        while current_time < morning_end_time:
            time_diff = TimeTools().time_diff(current_time, morning_end_time)
            if time_diff > 1.0:  # 至少有1小时时间
                attraction = self.attraction_planner.plan_attraction(
                    current_time, current_location, min(time_diff, 1.0), morning_end_time,
                    user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                if attraction and isinstance(attraction, dict):
                    day_plan["activities"].append(attraction)
                    current_location = attraction["position"]
                    current_time = attraction["end_time"]
                    print(f"[TPC_AGENT][DEBUG] 上午景点规划完成，当前位置: {current_location}, 当前时间: {current_time}")

                    
                    # 添加移动时间到下一个景点
                    current_time = TimeTools().add_time(current_time, 0.5)
                else:
                    # 如果无法规划景点，则退出循环
                    break
            else:
                # 如果时间不足，则退出循环
                break

        
        # 3. 规划午饭
        print("[TPC_AGENT][DEBUG] 规划午餐")
        lunch_start_time = TimeTools().add_time(current_time, 0.5)  # 当前时间后30分钟
        lunch_end_time = TimeTools().add_time(lunch_start_time, 1.0)  # 午餐约1小时
        lunch = self.meal_planner.plan_meal(
            'lunch', lunch_start_time, lunch_end_time, current_location,
            user_preferences, budget_planner, full_itinerary)
        if lunch and isinstance(lunch, dict):
            day_plan["activities"].append(lunch)
            current_location = lunch["position"]
            current_time = lunch["end_time"]
            print(f"[TPC_AGENT][DEBUG] 午餐规划完成，当前位置: {current_location}, 当前时间: {current_time}")
            lunch_scheduled = 1  # 标记午餐已安排
        
        # 4. 规划返程交通
        print("[TPC_AGENT][DEBUG] 规划返程交通")
        best_return = transport_selector.select_best_transport(
            self.tpc_agent.env, full_itinerary, user_preferences, direction='return')
        
        # 返程交通将在方法末尾添加到day_plan中
        print(f"[TPC_AGENT][DEBUG] 返程交通规划结果: {best_return}")
        
        if best_return is None:
            print("[TPC_AGENT][ERROR] 未找到返程交通选项")
            # 根据规范，即使没有返程交通，也要返回已规划的行程
            print(f"[TPC_AGENT][DEBUG] 单日行程规划完成，活动数: {len(day_plan['activities'])}")
            print(f"[TPC_AGENT][DEBUG] 最终行程: {day_plan}")
            return day_plan
            
        departure_time = best_return['BeginTime']
        print(f"[TPC_AGENT][DEBUG] 返程出发时间: {departure_time}")
        
        # 5. 根据返程交通的出发时间提前一个小时作为最迟出发时间
        latest_return_time = TimeTools().add_time(departure_time, -1.0)  # 提前1小时
        print(f"[TPC_AGENT][DEBUG] 最迟返回时间: {latest_return_time}")
        
        # 6. 规划两个景点和晚餐，如果时间不足就依次放弃
        print("[TPC_AGENT][DEBUG] 规划下午活动")
        afternoon_start_time = TimeTools().add_time(current_time, 0.5)  # 当前时间后30分钟
        
        # 先尝试规划两个景点和晚餐
        activities_to_add = []
        temp_location = current_location
        temp_time = afternoon_start_time
        temp_end_time = temp_time
        
        # 使用while循环规划下午景点直到晚餐或返程时间
        while temp_time < latest_return_time:
            time_diff = TimeTools().time_diff(temp_time, latest_return_time)
            if time_diff > 2.0:  # 至少有2小时时间（景点1.5小时+移动0.5小时）
                attraction = self.attraction_planner.plan_attraction(
                    temp_time, temp_location, 1.5, latest_return_time,
                    user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                if attraction and isinstance(attraction, dict):
                    activities_to_add.append(attraction)
                    temp_location = attraction["position"]
                    temp_time = attraction["end_time"]
                    temp_end_time = temp_time
                    
                    # 检查当前时间与返程交通时间是否小于1小时
                    if best_return and temp_time:
                        time_to_departure = TimeTools().time_diff(temp_time, best_return['BeginTime'])
                        if time_to_departure < 1.0:
                            # 如果小于1小时，放弃当前和后面的行程，直接接返程交通
                            print(f"[TPC_AGENT][DEBUG] 时间与返程交通冲突({time_to_departure}小时)，放弃当前和后面的行程")
                            break
                    
                    # 添加移动时间到下一个景点
                    temp_time = TimeTools().add_time(temp_time, 0.5)
                else:
                    # 如果无法规划景点，则退出循环
                    break
            else:
                # 如果时间不足，则退出循环
                break
        
        # 规划晚餐
        if temp_time < latest_return_time:
            time_diff = TimeTools().time_diff(temp_time, latest_return_time)
            if time_diff > 1.0:  # 至少有1小时时间
                dinner = self.meal_planner.plan_meal(
                    'dinner', temp_time, latest_return_time, temp_location,
                    user_preferences, budget_planner, full_itinerary)
                if dinner and isinstance(dinner, dict):
                    activities_to_add.append(dinner)
                    temp_end_time = dinner["end_time"]
                    dinner_scheduled = 1  # 标记晚餐已安排
                    
                    # 检查晚餐结束时间与返程交通时间是否小于1小时
                    if best_return and temp_end_time:
                        time_to_departure = TimeTools().time_diff(temp_end_time, best_return['BeginTime'])
                        if time_to_departure < 1.0:
                            # 如果小于1小时，放弃当前和后面的行程，直接接返程交通
                            print(f"[TPC_AGENT][DEBUG] 晚餐时间与返程交通冲突({time_to_departure}小时)，放弃当前和后面的行程")
                            activities_to_add.pop()  # 移除刚刚添加的晚餐
                            # 注意：这里不能使用break，因为它不在循环内部
                            # 可以通过设置标志位来跳出后续处理
                            # 但由于这是在循环外部的条件判断，直接继续执行后续代码即可
        
        # 如果所有活动都能安排下，则添加到行程中
        if len(activities_to_add) >= 3:  # 两个景点+晚餐
            print("[TPC_AGENT][DEBUG] 可以安排两个景点和晚餐")
            day_plan["activities"].extend(activities_to_add)
            current_location = activities_to_add[-1]["position"] if activities_to_add[-1].get("position") else current_location
            current_time = temp_end_time
        elif len(activities_to_add) == 2:  # 两个景点
            print("[TPC_AGENT][DEBUG] 可以安排两个景点")
            day_plan["activities"].extend(activities_to_add)
            current_location = activities_to_add[-1]["position"] if activities_to_add[-1].get("position") else current_location
            current_time = temp_end_time
        elif len(activities_to_add) == 1:  # 一个景点
            print("[TPC_AGENT][DEBUG] 可以安排一个景点")
            day_plan["activities"].extend(activities_to_add)
            current_location = activities_to_add[-1]["position"] if activities_to_add[-1].get("position") else current_location
            current_time = temp_end_time
        else:
            # 尝试只安排一个景点和晚餐
            activities_to_add = []
            temp_location = current_location
            temp_time = afternoon_start_time
            temp_end_time = temp_time
            
            # 规划一个下午景点
            if temp_time < latest_return_time:
                time_diff = TimeTools().time_diff(temp_time, latest_return_time)
                if time_diff > 2.0:  # 至少有2小时时间
                    afternoon_attraction = self.attraction_planner.plan_attraction(
                        temp_time, temp_location, 1.5, latest_return_time,
                        user_preferences, budget_planner, full_itinerary, lunch_scheduled, dinner_scheduled)
                    if afternoon_attraction and isinstance(afternoon_attraction, dict):
                        activities_to_add.append(afternoon_attraction)
                        temp_location = afternoon_attraction["position"]
                        temp_time = afternoon_attraction["end_time"]
                        temp_end_time = temp_time
                        
                        # 规划晚餐
                        temp_time = TimeTools().add_time(temp_time, 0.5)  # 加上移动时间
                        if temp_time < latest_return_time:
                            time_diff = TimeTools().time_diff(temp_time, latest_return_time)
                            if time_diff > 1.0:  # 至少有1小时时间
                                dinner = self.meal_planner.plan_meal(
                                    'dinner', temp_time, latest_return_time, temp_location,
                                    user_preferences, budget_planner, full_itinerary)
                                if dinner and isinstance(dinner, dict):
                                    activities_to_add.append(dinner)
                                    temp_end_time = dinner["end_time"]
                                    dinner_scheduled = 1  # 标记晚餐已安排
            
            # 如果能安排一个景点和晚餐，则添加到行程中
            if len(activities_to_add) == 2:  # 一个景点+晚餐
                print("[TPC_AGENT][DEBUG] 可以安排一个景点和晚餐")
                day_plan["activities"].extend(activities_to_add)
                current_location = activities_to_add[-1]["position"] if activities_to_add[-1].get("position") else current_location
                current_time = temp_end_time
            elif len(activities_to_add) == 1:  # 一个景点
                print("[TPC_AGENT][DEBUG] 可以安排一个景点")
                day_plan["activities"].extend(activities_to_add)
                current_location = activities_to_add[-1]["position"] if activities_to_add[-1].get("position") else current_location
                current_time = temp_end_time
            else:
                # 最后尝试只安排晚餐
                temp_time = afternoon_start_time
                if temp_time < latest_return_time:
                    time_diff = TimeTools().time_diff(temp_time, latest_return_time)
                    if time_diff > 1.0:  # 至少有1小时时间
                        dinner = self.meal_planner.plan_meal(
                            'dinner', temp_time, latest_return_time, current_location,
                            user_preferences, budget_planner, full_itinerary)
                        if dinner and isinstance(dinner, dict):
                            print("[TPC_AGENT][DEBUG] 只能安排晚餐")
                            day_plan["activities"].append(dinner)
                            current_location = dinner["position"]
                            current_time = dinner["end_time"]
                            dinner_scheduled = 1  # 标记晚餐已安排
        
        # 最后添加返程交通到行程中，确保它在最后
        print(f"[TPC_AGENT][DEBUG] 准备添加返程交通到行程，best_return: {best_return}")
        print(f"[TPC_AGENT][DEBUG] 当前位置: {current_location}, 返程出发时间: {departure_time}")
        if best_return:
            print("[TPC_AGENT][DEBUG] 添加返程交通到行程")
            intercity_from = best_return.get("From")
            if not intercity_from:
                intercity_from = best_return.get("start")
            print(f"[TPC_AGENT][DEBUG] 返程出发点: {intercity_from}")
                
            # 规划市内交通去机场/高铁站
            transport_items = []
            print(f"[TPC_AGENT][DEBUG] 检查是否需要市内交通: current_location({current_location}) != intercity_from({intercity_from}) = {current_location != intercity_from}")
            if current_location != intercity_from:
                # 使用市内交通规划器计算交通方式
                from .plan_city_transport import CityTransportPlanner
                city_transport_planner = CityTransportPlanner(self)
                
                # 计算必须在出发前1小时到达机场/高铁站
                required_arrival_time = TimeTools().add_time(departure_time, -1.0)
                print(f"[TPC_AGENT][DEBUG] 要求到达时间: {required_arrival_time}")
                
                # 根据规范，应该使用target_city作为城市参数
                print(f"[TPC_AGENT][DEBUG] 规划市内交通: 从 {current_location} 到 {intercity_from}")
                best_transport = city_transport_planner.plan_transport(
                    self.tpc_agent.env,
                    target_city,  # 使用目标城市而不是从current_location解析
                    current_location,
                    intercity_from,  # 前往出发点（机场或高铁站）
                    required_arrival_time,  # 必须在这个时间前到达
                    user_preferences
                )
                print(f"[TPC_AGENT][DEBUG] 市内交通规划结果: {best_transport}")
                
                # 将市内交通作为跨城交通的transport字段
                if best_transport and 'transports' in best_transport:
                    # 多段交通信息
                    print("[TPC_AGENT][DEBUG] 处理多段市内交通")
                    for transport in best_transport['transports']:
                        transport_item = {
                            "start": transport['start'],
                            "end": transport['end'],
                            "mode": transport['mode'],
                            "start_time": transport['start_time'],
                            "end_time": transport['end_time'],
                            "price": transport.get('price', transport.get('cost', 0) / transport.get('tickets', 1)),
                            "cost": transport.get('cost', 0),
                            "distance": transport['distance']
                        }
                        # 根据交通方式设置相应的数量字段
                        if transport['mode'] == 'taxi':
                            transport_item["cars"] = transport.get('cars', 1)
                        else:
                            transport_item["tickets"] = transport.get('tickets', 1)
                        transport_items.append(transport_item)
                        print(f"[TPC_AGENT][DEBUG] 添加市内交通段: {transport_item}")
                elif best_transport and 'mode' in best_transport:
                    # 单段交通信息
                    print("[TPC_AGENT][DEBUG] 处理单段市内交通")
                    transport_item = {
                        "start": best_transport['start'],
                        "end": best_transport['end'],
                        "mode": best_transport['mode'],
                        "start_time": best_transport['start_time'],
                        "end_time": best_transport['end_time'],
                        "price": best_transport.get('price', best_transport.get('cost', 0) / best_transport.get('tickets', 1)),
                        "cost": best_transport.get('cost', 0),
                        "distance": best_transport['distance']
                    }
                    # 根据交通方式设置相应的数量字段
                    if best_transport['mode'] == 'taxi':
                        transport_item["cars"] = best_transport.get('cars', 1)
                    else:
                        transport_item["tickets"] = best_transport.get('tickets', 1)
                    transport_items.append(transport_item)
                    print(f"[TPC_AGENT][DEBUG] 添加市内交通段: {transport_item}")
                else:
                    print("[TPC_AGENT][DEBUG] 未找到合适的市内交通方式")
                
            # 添加返程跨城交通到行程中，确保它在最后
            print(f"[TPC_AGENT][DEBUG] 添加返程跨城交通，类型: {best_return.get('type')}")
            if best_return.get('type') == 'airplane':
                # 飞机跨城交通
                transport_activity = {
                    "type": "airplane",
                    "start_time": best_return['BeginTime'],
                    "end_time": best_return['ArrivalTime'],
                    "cost": best_return.get('Cost', best_return.get('cost', 0)),
                    "price": best_return.get('PerPersonCost', 0) if 'PerPersonCost' in best_return else (best_return.get('Cost', best_return.get('cost', 0))/full_itinerary.get('people_number', 1)),
                    "position": best_return['From'],  # 只包含出发地，不包含目的地
                    "FlightID": best_return['FlightID'],
                    "start": best_return['From'],
                    "end": best_return['To'],
                    "transports": transport_items,
                    "tickets": full_itinerary.get('people_number', 1)
                }
                day_plan["activities"].append(transport_activity)
                print(f"[TPC_AGENT][DEBUG] 添加飞机交通: {transport_activity}")
            elif best_return.get('type') == 'train':
                # 火车跨城交通
                transport_activity = {
                    "type": "train",
                    "start_time": best_return['BeginTime'],
                    "end_time": best_return['ArrivalTime'],
                    "cost": best_return.get('Cost', best_return.get('cost', 0)),
                    "price": best_return.get('PerPersonCost', 0) if 'PerPersonCost' in best_return else (best_return.get('Cost', best_return.get('cost', 0))/full_itinerary.get('people_number', 1)),
                    "position": best_return['From'],  # 只包含出发地，不包含目的地
                    "TrainID": best_return['TrainID'],
                    "start": best_return['From'],
                    "end": best_return['To'],
                    "transports": transport_items,
                    "tickets": full_itinerary.get('people_number', 1)
                }
                day_plan["activities"].append(transport_activity)
                print(f"[TPC_AGENT][DEBUG] 添加火车交通: {transport_activity}")
        else:
            print("[TPC_AGENT][DEBUG] best_return为None，跳过规划前往机场或高铁站的交通")

        print(f"[TPC_AGENT][DEBUG] 单日行程规划完成，活动数: {len(day_plan['activities'])}")
        print(f"[TPC_AGENT][DEBUG] 最终行程: {day_plan}")
        return day_plan


    def _create_intercity_transport_activity(self, intercity_transport):
        """
        创建跨城交通活动项
        
        Args:
            intercity_transport (dict): 跨城交通信息
            
        Returns:
            dict: 跨城交通活动项
        """
        # 创建交通活动项
        transport_activity = {
            "type": intercity_transport['type'],
            "start_time": intercity_transport['BeginTime'],
            "end_time": intercity_transport['ArrivalTime'],
            "cost": intercity_transport.get('Cost', intercity_transport.get('cost', 0)),
            "price": intercity_transport.get('price') ,
            "tickets": intercity_transport.get('tickets', 1),
            "position": intercity_transport.get('From') if 'From' in intercity_transport else intercity_transport.get('start'),  # 只包含出发地，不包含目的地
            "start": intercity_transport.get('From') if 'From' in intercity_transport else intercity_transport.get('start'),
            "end": intercity_transport.get('To') if 'To' in intercity_transport else intercity_transport.get('end')
        }
        
        # 根据交通类型添加特定字段
        if intercity_transport['type'] == 'train':
            transport_activity["TrainID"] = intercity_transport.get('TrainID')
        elif intercity_transport['type'] == 'airplane':
            transport_activity["FlightID"] = intercity_transport.get('FlightID')
            
        # 移除None字段
        transport_activity = {k: v for k, v in transport_activity.items() if v is not None}
        
        return transport_activity
