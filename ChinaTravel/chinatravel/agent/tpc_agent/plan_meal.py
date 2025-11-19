class MealPlanner:
    """
    餐饮规划器
    负责根据时间、位置、偏好等条件规划合适的餐饮活动
    """

    def __init__(self, day_planner):
        """
        初始化餐饮规划器
        
        Args:
            day_planner (DayPlanner): 日行程规划器实例
        """
        self.day_planner = day_planner
        # 初始化市内交通规划器
        from .plan_city_transport import CityTransportPlanner
        self.city_transport_planner = CityTransportPlanner(day_planner)
        
        # 已访问的餐厅列表，用于避免重复访问
        self.visited_restaurants = []
        
        # 本地特色菜系映射
        self.local_cuisine_mapping = {
            '北京': ['北京菜', '小吃', '火锅', '茶馆/茶室'],
            '成都': ['川菜', '火锅', '小吃', '茶馆/茶室'],
            '重庆': ['川菜', '火锅', '小吃'],
            '广州': ['粤菜', '海鲜', '小吃'],
            '南京': ['江浙菜', '小吃'],
            '上海': ['本帮菜', '江浙菜', '小吃'],
            '深圳': ['粤菜', '海鲜'],
            '苏州': ['江浙菜', '小吃'],
            '武汉': ['湖北菜', '小吃']
        }

    def plan_meal(self, meal_type, start_time, end_time, current_location, preferences, budget_tracker, full_itinerary):
        """
        规划餐饮活动
        
        Args:
            meal_type (str): 餐饮类型 ('breakfast', 'lunch', 'dinner')
            start_time (str): 开始时间
            end_time (str): 结束时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            full_itinerary (dict): 完整行程参数
            
        Returns:
            dict: 餐饮活动详情
        """
        # print(f"[TPC_AGENT][DEBUG] 开始规划餐饮: {meal_type}, 时间范围: {start_time}-{end_time}, 当前位置: {current_location}")

        target_city = full_itinerary.get('target_city')
        # print(f"[TPC_AGENT][DEBUG] 目标城市: {target_city}")
        
        # 打印已访问的餐厅列表，避免重复访问
        # print(f"[TPC_AGENT][DEBUG] 已访问餐厅列表: {self.visited_restaurants}")
        
        # 1. 如果用户有要求吃某类菜
        if preferences.dining_preferences.get('cuisines'):
            # print("[TPC_AGENT][DEBUG] 根据用户想吃的菜系规划餐饮")
            result = self._plan_meal_by_cuisine_preference(
                meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city)
            if result:
                return result
            else:
                # print(f"[TPC_AGENT][ERROR] 根据用户想吃的菜系规划餐饮失败: {meal_type}")
                # 如果指定菜系规划失败，调用默认情况的函数
                print(f"[TPC_AGENT][DEBUG] 根据用户想吃的菜系规划餐饮失败，调用默认方法: {meal_type}")
                result = self._plan_meal_default(
                    meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city)
                if result:
                    return result
                else:
                    print(f"[TPC_AGENT][ERROR] 使用默认方法规划餐饮也失败了: {meal_type}")
        
        # 2. 如果用户要求避免某类菜系
        if preferences.dining_preferences.get('exclude_cuisines'):
            # print("[TPC_AGENT][DEBUG] 通过排除用户不喜欢的菜系来规划餐饮")
            result = self._plan_meal_by_excluding_cuisines(
                meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city)
            if result:
                return result
            else:
                # print(f"[TPC_AGENT][ERROR] 通过排除用户不喜欢的菜系规划餐饮失败: {meal_type}")
                pass
        
        # 3. 如果有必吃餐厅
        if preferences.dining_preferences.get('must_try'):
            # print("[TPC_AGENT][DEBUG] 根据用户必吃餐厅列表规划餐饮")
            planned_meal = self._plan_meal_by_must_try(
                meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city, full_itinerary)
            if planned_meal:
                return planned_meal
            else:
                print(f"[TPC_AGENT][ERROR] 根据用户必吃餐厅列表规划餐饮失败: {meal_type}")
                # 如果必吃餐厅规划失败，调用默认方法作为回退策略
                print(f"[TPC_AGENT][DEBUG] 调用默认方法规划餐饮: {meal_type}")
                result = self._plan_meal_default(
                    meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city)
                if result:
                    return result
                else:
                    print(f"[TPC_AGENT][ERROR] 使用默认方法规划餐饮也失败了: {meal_type}")
        
        # 4. 如果用户有饮食限制
        if preferences.dining_preferences.get('dietary_restrictions'):
            # print("[TPC_AGENT][DEBUG] 根据用户饮食限制规划餐饮")
            result = self._plan_meal_by_dietary_restrictions(
                meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city)
            if result:
                return result
            else:
                # print(f"[TPC_AGENT][ERROR] 根据用户饮食限制规划餐饮失败: {meal_type}")
                pass
        
        # 5. 如果优先本地特色
        if preferences.dining_preferences.get('local_cuisine_priority'):
            # print("[TPC_AGENT][DEBUG] 根据本地特色菜系优先规划餐饮")
            result = self._plan_meal_by_local_cuisine(
                meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city)
            if result:
                return result
            else:
                # print(f"[TPC_AGENT][ERROR] 根据本地特色菜系优先规划餐饮失败: {meal_type}")
                pass
        
        # 默认情况：获取附近的餐厅
        # print("[TPC_AGENT][DEBUG] 使用默认方法规划餐饮")
        result = self._plan_meal_default(
            meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city)
        if result:
            return result
        else:
            # print(f"[TPC_AGENT][ERROR] 使用默认方法规划餐饮失败: {meal_type}")
            return None

    def _plan_meal_from_list(self, restaurants_list, meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city):
        """
        从餐厅列表中规划餐饮活动
        
        该函数遍历给定的餐厅列表，为每个餐厅计算交通时间和成本，验证是否符合预算和时间约束，
        并选择第一个满足所有条件的餐厅作为餐饮活动。
        
        Args:
            restaurants_list (list): 餐厅信息列表，每个元素是一个包含餐厅详细信息的字典
            meal_type (str): 餐饮类型，可选值为 'breakfast', 'lunch', 'dinner'
            start_time (str): 餐饮活动的最早开始时间，格式为 "HH:MM"
            end_time (str): 餐饮活动的最晚结束时间，格式为 "HH:MM"
            current_location (str): 当前位置坐标或地点名称
            preferences (UserPreferences): 用户偏好设置对象，包含用户的餐饮偏好
            budget_tracker (BudgetTracker): 预算跟踪器对象，用于检查和更新预算
            target_city (str): 目标城市名称
            
        Returns:
            dict: 餐饮活动详情，包含以下字段：
                - type (str): 活动类型，与meal_type相同
                - meal_type (str): 餐饮类型
                - start_time (str): 实际开始时间（到达餐厅的时间）
                - end_time (str): 实际结束时间（用餐结束后的时间）
                - cost (float): 餐饮费用
                - position (str): 餐厅位置或名称
                - transport (list): 到达餐厅的交通信息列表
                如果没有找到合适的餐厅，则返回None
                
        处理流程：
        1. 遍历餐厅列表中的每个餐厅
        2. 检查预算是否足够支付该餐厅的费用
        3. 计算从当前位置到餐厅的交通信息
        4. 验证到达时间和用餐结束时间是否在允许范围内
        5. 如果所有条件都满足，则构建餐饮活动并返回
        """
        print(f"[TPC_AGENT][DEBUG] 从列表中规划餐饮: {meal_type}, 餐厅数量: {len(restaurants_list)}")
        if not restaurants_list:
            # print("[TPC_AGENT][ERROR] 餐厅列表为空")
            return None
        
        # 先筛选掉午夜营业的餐厅
        filtered_restaurants = self._filter_midnight_restaurants(restaurants_list)
        # print(f"[TPC_AGENT][DEBUG] 过滤午夜餐厅后数量: {len(filtered_restaurants)}")
        
        # 再筛选掉已访问的餐厅
        filtered_restaurants = [r for r in filtered_restaurants if r.get('name', '') not in self.visited_restaurants]
        # print(f"[TPC_AGENT][DEBUG] 筛选后餐厅数量: {len(filtered_restaurants)}")
        
        # 遍历餐厅列表，选择第一个符合预算和时间要求的餐厅
        for i, restaurant in enumerate(filtered_restaurants):
            # print(f"[TPC_AGENT][DEBUG] 尝试第 {i+1} 个餐厅: {restaurant.get('name', '')}")
            # 检查预算是否足够
            cost = restaurant.get('price', 0)
            # print(f"[TPC_AGENT][DEBUG] 餐厅费用: {cost}")
            if budget_tracker and not budget_tracker.check_budget_availability(cost, 'food'):
                # print("[TPC_AGENT][DEBUG] 预算不足，跳过该餐厅")
                continue
            
            # 获取餐厅详细信息
            restaurant_name = restaurant.get('name', '')
            restaurant_position = restaurant.get('position', restaurant_name)
            print(f"[TPC_AGENT][DEBUG] 尝试选择餐厅: {restaurant_name}, 位置: {restaurant_position}, 费用: {cost}")
            
            # 规划到餐厅的交通
            env = self.day_planner.tpc_agent.env
            transport_to_restaurant = self.city_transport_planner.plan_transport(
                env, target_city, current_location, restaurant_position, start_time, preferences)
            
            if not transport_to_restaurant:
                print("[TPC_AGENT][DEBUG] 无法规划到餐厅的交通，跳过该餐厅")
                continue
            
            # 处理交通信息格式，确保符合output_schema要求
            # 如果交通信息包含transports字段（多段交通），则直接使用该字段作为transport
            if 'transports' in transport_to_restaurant:
                transport_list = transport_to_restaurant['transports']
                # 为每段交通设置相应的数量字段
                for transport_item in transport_list:
                    if transport_item['mode'] == 'taxi':
                        transport_item['cars'] = transport_item.get('cars', 1)
                    else:
                        transport_item['tickets'] = transport_item.get('tickets', 1)
            else:
                # 单段交通，保持原有逻辑
                transport_list = [transport_to_restaurant]
                # 根据交通方式设置相应的数量字段
                if transport_to_restaurant['mode'] == 'taxi':
                    transport_to_restaurant['cars'] = transport_to_restaurant.get('cars', 1)
                else:
                    transport_to_restaurant['tickets'] = transport_to_restaurant.get('tickets', 1)
            
            # 计算到达餐厅的时间
            arrival_time = transport_to_restaurant['end_time']
            print(f"[TPC_AGENT][DEBUG] 到达餐厅时间: {arrival_time}")
            
            # 获取餐厅的开放时间信息
            restaurant_id = restaurant.get('id')
            restaurant_open_time = "09:00"  # 默认开放时间
            if restaurant_id:
                open_time_result = env(f"restaurants_select('{target_city}', 'id', lambda x: x == {restaurant_id})")
                if open_time_result["success"] and len(open_time_result["data"]) > 0:
                    open_time_row = open_time_result["data"].iloc[0]
                    # 获取餐厅的开放时间（opentime字段）
                    restaurant_open_time = open_time_row.get('opentime', '09:00')
                    print(f"[TPC_AGENT][DEBUG] 餐厅开放时间: {restaurant_open_time}")
                else:
                    print(f"[TPC_AGENT][DEBUG] 无法获取餐厅开放时间，使用默认时间: {restaurant_open_time}")
            
            # 如果到达时间早于餐厅开放时间，将用餐开始时间调整为餐厅开放时间
            from datetime import datetime, timedelta
            start_time_obj = datetime.strptime(start_time, "%H:%M")
            arrival_time_obj = datetime.strptime(arrival_time, "%H:%M")
            end_time_obj = datetime.strptime(end_time, "%H:%M")
            restaurant_open_time_obj = datetime.strptime(restaurant_open_time, "%H:%M")
            
            # 确定实际用餐开始时间
            # 如果到达时间晚于餐厅开放时间，则用餐开始时间为到达时间
            # 如果到达时间早于餐厅开放时间，则用餐开始时间为餐厅开放时间
            if arrival_time_obj >= restaurant_open_time_obj:
                actual_meal_start_time = arrival_time
                actual_meal_start_time_obj = arrival_time_obj
            else:
                actual_meal_start_time = restaurant_open_time
                actual_meal_start_time_obj = restaurant_open_time_obj
            
            #print(f"[TPC_AGENT][DEBUG] 实际用餐开始时间: {actual_meal_start_time}")
            # 如果用餐开始时间晚于结束时间，则跳过该餐厅
            if actual_meal_start_time_obj > end_time_obj:
                #print("[TPC_AGENT][DEBUG] 用餐开始时间晚于结束时间，跳过该餐厅")
                continue
            
            # 计算用餐结束时间（用餐时间设置为30分钟）
            meal_duration = 30  # 分钟
            meal_end_time_obj = actual_meal_start_time_obj + timedelta(minutes=meal_duration)
            meal_end_time = meal_end_time_obj.strftime("%H:%M")
            #print(f"[TPC_AGENT][DEBUG] 用餐结束时间: {meal_end_time}")
            
            # 检查用餐结束时间是否超过允许的结束时间
            if meal_end_time_obj > end_time_obj:
                print("[TPC_AGENT][DEBUG] 用餐结束时间超过允许的结束时间，跳过该餐厅")
                continue
            
            # 检查用餐开始时间和结束时间是否都在餐厅营业时间内
            restaurant_id = restaurant.get('id')
            if restaurant_id:
                # 检查用餐开始时间是否在营业时间内
                is_open_at_start = env(f"restaurants_id_is_open('{target_city}', {restaurant_id}, '{actual_meal_start_time}')")
                # 检查用餐结束时间是否在营业时间内
                is_open_at_end = env(f"restaurants_id_is_open('{target_city}', {restaurant_id}, '{meal_end_time}')")
                
                if not (is_open_at_start['success'] and is_open_at_start['data']):
                    #print(f"[TPC_AGENT][DEBUG] 用餐开始时间 {actual_meal_start_time} 不在餐厅营业时间内，跳过该餐厅")
                    continue
                
                if not (is_open_at_end['success'] and is_open_at_end['data']):
                    #print(f"[TPC_AGENT][DEBUG] 用餐结束时间 {meal_end_time} 不在餐厅营业时间内，跳过该餐厅")
                    continue
            
            # 更新预算
            if budget_tracker:
                budget_tracker.update_budget(cost, 'food')
            
            # 将新餐厅加入已访问列表
            if restaurant_name and restaurant_name not in self.visited_restaurants:
                self.visited_restaurants.append(restaurant_name)
                #print(f"[TPC_AGENT][DEBUG] 将餐厅 {restaurant_name} 添加到已访问列表")
            
            # 获取实际人数，如果为None则默认为1
            people_number = self.day_planner.people_num or 1
            
            # 构造餐饮活动
            meal_activity = {
                "type": meal_type,
                "start_time": actual_meal_start_time,
                "end_time": meal_end_time,
                "price": cost,
                "people_number": people_number,
                "cost": cost * people_number,
                "position": restaurant_position,
                "transports": transport_list
            }
            
            #print(f"[TPC_AGENT][DEBUG] 成功规划餐饮: {meal_activity}")
            return meal_activity
        
        print("[TPC_AGENT][DEBUG] 没有合适的餐饮")
        return None

    def _plan_meal_by_cuisine_preference(self, meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city):
        """
        根据用户想吃的菜系规划餐饮
        
        Args:
            meal_type (str): 餐饮类型
            start_time (str): 开始时间
            end_time (str): 结束时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            target_city (str): 目标城市
            
        Returns:
            dict: 餐饮活动详情
        """
        print(f"[TPC_AGENT][DEBUG] 根据菜系偏好规划餐饮: {meal_type}")
        preferred_cuisines = preferences.dining_preferences.get('cuisines', [])
        env = self.day_planner.tpc_agent.env

        # 根据餐食类型设置时间范围
        if meal_type == 'lunch':
            # 午餐时间范围 [11:00-14:00]
            meal_start_time = max(start_time, "11:00")
            meal_end_time = min(end_time, "14:00")
            # 检查时间是否有效
            if meal_start_time >= meal_end_time:
                print(f"[TPC_AGENT][DEBUG] 午餐时间无效: {meal_start_time} >= {meal_end_time}")
                return None
        elif meal_type == 'dinner':
            # 晚餐时间范围 [17:00-20:00]
            meal_start_time = max(start_time, "17:00")
            meal_end_time = min(end_time, "20:00")
            # 检查时间是否有效
            if meal_start_time >= meal_end_time:
                print(f"[TPC_AGENT][DEBUG] 晚餐时间无效: {meal_start_time} >= {meal_end_time}")
                return None
        else:
            # 其他餐食类型使用原始时间
            meal_start_time = start_time
            meal_end_time = end_time

        # 第1步：查看可用的菜系类型
        cuisine_list_result = env(f"restaurants_cuisine('{target_city}')")
        if cuisine_list_result["success"]:
            cuisine_list = cuisine_list_result["data"]
            print(f"[TPC_AGENT][DEBUG] 获取到城市 {target_city} 的菜系类型列表: {cuisine_list}")
            
            # 获取所有偏好菜系的餐厅
            all_restaurants = []
            for cuisine_type in cuisine_list:
                # 只获取偏好菜系的餐厅
                if cuisine_type in preferred_cuisines:
                    restaurants_result = env(f"restaurants_select('{target_city}', 'cuisine', lambda x: x == '{cuisine_type}')")
                    if restaurants_result["success"]:
                        for _, row in restaurants_result["data"].iterrows():
                            restaurant_detail = row.to_dict()
                            # 避免重复添加餐厅
                            if restaurant_detail not in all_restaurants:
                                all_restaurants.append(restaurant_detail)
            
            print(f"[TPC_AGENT][DEBUG] 获取到城市 {target_city} 的所有偏好菜系餐厅共 {len(all_restaurants)} 个")
            
            # 筛选偏好菜系餐厅
            filtered_restaurants = []
            for restaurant in all_restaurants:
                cuisine = restaurant.get('cuisine', '')
                if cuisine in preferred_cuisines:
                    filtered_restaurants.append(restaurant)
            
            print(f"[TPC_AGENT][DEBUG] 从 {len(all_restaurants)} 个餐厅中筛选出 {len(filtered_restaurants)} 个偏好菜系餐厅")
            
            if filtered_restaurants:
                # 使用通用方法处理餐厅验证和规划
                result = self._plan_meal_from_list(
                    filtered_restaurants, meal_type, meal_start_time, meal_end_time, 
                    current_location, preferences, budget_tracker, target_city
                )
                
                # 如果成功规划了餐饮，移除用户偏好中的菜系偏好，避免重复规划
                if result and hasattr(preferences, 'dining_preferences') and 'cuisines' in preferences.dining_preferences:
                    planned_restaurant_name = result.get('position', '')
                    print(f"[TPC_AGENT][DEBUG] 成功规划菜系偏好餐厅 {planned_restaurant_name}，移除菜系偏好 {preferences.dining_preferences['cuisines']}")
                    preferences.dining_preferences['cuisines'] = []
                
                return result
        
        # 如果按菜系筛选失败，使用原来的逻辑作为回退
        print("[TPC_AGENT][DEBUG] 按菜系筛选失败，使用回退方法")
        # 动态扩大距离，直到有5个餐厅
        distances = [3.0, 5.0, 8.0, 10.0, 15.0]
        restaurants_list = []
        for dist in distances:
            result = env(f"restaurants_nearby('{target_city}', '{current_location}', 20, {dist})")
            print(f"[TPC_AGENT][DEBUG] restaurants_nearby 距离: {dist}km, 调用结果: success={result['success']}")
            if result["success"] and not isinstance(result["data"], str):
                for _, row in result["data"].iterrows():
                    restaurant_detail = row.to_dict()
                    # 检查餐厅是否已在restaurants_list中
                    restaurant_name = restaurant_detail.get('name', '')
                    if restaurant_name not in [r.get('name', '') for r in restaurants_list]:
                        restaurants_list.append(restaurant_detail)
            print(f"[TPC_AGENT][DEBUG] 当前餐厅数量: {len(restaurants_list)}")
            if len(restaurants_list) >= 5:
                break
        # 1.2 按照菜系偏好筛选
        filtered_restaurants = []
        for restaurant in restaurants_list:
            cuisine = restaurant.get('cuisine', '')
            if any(pref in cuisine for pref in preferred_cuisines):
                filtered_restaurants.append(restaurant)
        print(f"[TPC_AGENT][DEBUG] 找到 {len(filtered_restaurants)} 个符合菜系偏好的餐厅")
        restaurants_list = filtered_restaurants
        # 使用通用方法处理餐厅验证和规划
        result = self._plan_meal_from_list(
            restaurants_list, meal_type, meal_start_time, meal_end_time, 
            current_location, preferences, budget_tracker, target_city
        )
        
        # 如果成功规划了餐饮，移除用户偏好中的菜系偏好，避免重复规划
        if result and hasattr(preferences, 'dining_preferences') and 'cuisines' in preferences.dining_preferences:
            planned_restaurant_name = result.get('position', '')
            print(f"[TPC_AGENT][DEBUG] 成功规划菜系偏好餐厅 {planned_restaurant_name}，移除菜系偏好 {preferences.dining_preferences['cuisines']}")
            preferences.dining_preferences['cuisines'] = []
        
        return result

    def _plan_meal_by_excluding_cuisines(self, meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city):
        """
        通过排除用户不喜欢的菜系来规划餐饮
        
        Args:
            meal_type (str): 餐饮类型
            start_time (str): 开始时间
            end_time (str): 结束时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            target_city (str): 目标城市
            
        Returns:
            dict: 餐饮活动详情
        """
        # print(f"[TPC_AGENT][DEBUG] 通过排除不喜欢的菜系规划餐饮: {meal_type}")
        # 2.1 用nearby获取前10个餐厅
        restaurants_list = self._get_nearby_restaurants(target_city, current_location, 10)
        # print(f"[TPC_AGENT][DEBUG] 获取到 {len(restaurants_list)} 个附近餐厅")
        
        # 筛掉用户避免的菜系
        exclude_cuisines = preferences.dining_preferences.get('exclude_cuisines', [])
        filtered_restaurants = self._filter_restaurants_by_excluded_cuisines(restaurants_list, exclude_cuisines)
        # print(f"[TPC_AGENT][DEBUG] 排除不喜欢的菜系后剩余 {len(filtered_restaurants)} 个餐厅")
        
        # 如果不足3个，再补充一次，再筛选（直到有5个餐厅）
        while len(filtered_restaurants) < 3:
            # 获取更多餐厅
            # print("[TPC_AGENT][DEBUG] 餐厅数量不足，获取更多餐厅")
            more_restaurants = self._get_nearby_restaurants(target_city, current_location, 20)
            restaurants_list.extend(more_restaurants)
            filtered_restaurants = self._filter_restaurants_by_excluded_cuisines(restaurants_list, exclude_cuisines)
            if len(more_restaurants) < 10:  # 没有更多餐厅了
                break
        
        # 使用通用方法处理餐厅验证和规划
        return self._plan_meal_from_list(
            filtered_restaurants, meal_type, start_time, end_time, 
            current_location, preferences, budget_tracker, target_city
        )

    def _plan_meal_by_dietary_restrictions(self, meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city):
        """
        根据用户饮食限制规划餐饮
        
        Args:
            meal_type (str): 餐饮类型
            start_time (str): 开始时间
            end_time (str): 结束时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            target_city (str): 目标城市
            
        Returns:
            dict: 餐饮活动详情
        """
        # print(f"[TPC_AGENT][DEBUG] 根据饮食限制规划餐饮: {meal_type}")
        # 4.1 获取所有餐厅
        dietary_restrictions = preferences.dining_preferences.get('dietary_restrictions', [])
        # print(f"[TPC_AGENT][DEBUG] 饮食限制: {dietary_restrictions}")
        restaurants_list = []
        
        env = self.day_planner.tpc_agent.env
        result = env(f"restaurants_keys('{target_city}')")
        # print(f"[TPC_AGENT][DEBUG] restaurants_keys 调用结果: success={result['success']}")
        if result["success"]:
            for restaurant_key, _ in result["data"]:
                detail_result = env(f"restaurants_select('{target_city}', 'name', lambda x: x == '{restaurant_key}')")
                # print(f"[TPC_AGENT][DEBUG] restaurants_select('{target_city}', 'name', lambda x: x == '{restaurant_key}') 调用结果: success={detail_result['success']}")
                if detail_result["success"] and len(detail_result["data"]) > 0:
                    restaurant = detail_result["data"].iloc[0].to_dict()
                    # 检查餐厅是否已在restaurants_list中
                    restaurant_name = restaurant.get('name', '')
                    if restaurant_name not in [r.get('name', '') for r in restaurants_list]:
                        # 筛选符合饮食限制的餐厅
                        cuisine = restaurant.get('cuisine', '')
                        if any(restriction in cuisine for restriction in dietary_restrictions):
                            restaurants_list.append(restaurant)
        
        # print(f"[TPC_AGENT][DEBUG] 找到 {len(restaurants_list)} 个符合饮食限制的餐厅")
        # 使用通用方法处理餐厅验证和规划
        return self._plan_meal_from_list(
            restaurants_list, meal_type, start_time, end_time, 
            current_location, preferences, budget_tracker, target_city
        )

    def _plan_meal_by_local_cuisine(self, meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city):
        """
        根据本地特色菜系优先规划餐饮
        
        Args:
            meal_type (str): 餐饮类型
            start_time (str): 开始时间
            end_time (str): 结束时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            target_city (str): 目标城市
            
        Returns:
            dict: 餐饮活动详情
        """
        # print(f"[TPC_AGENT][DEBUG] 根据本地特色菜系优先规划餐饮: {meal_type}")
        # 获取本地特色菜系
        preferred_cuisines = self.local_cuisine_mapping.get(target_city, [])
        # print(f"[TPC_AGENT][DEBUG] 目标城市的本地特色菜系: {preferred_cuisines}")
        
        # 5.1 获取当前最近的20个餐厅，如果不够则扩大范围
        distances = [3.0, 5.0, 8.0, 10.0, 15.0]
        restaurants_list = []
        for dist in distances:
            temp_restaurants = self._get_nearby_restaurants(target_city, current_location, 20, dist)
            # 合并新获取的餐厅并去重
            for restaurant in temp_restaurants:
                restaurant_name = restaurant.get('name', '')
                if restaurant not in restaurants_list:
                    restaurants_list.append(restaurant)
            # print(f"[TPC_AGENT][DEBUG] 当前餐厅数量: {len(restaurants_list)}, 搜索半径: {dist}km")
            if len(restaurants_list) >= 3:  # 至少获取3个餐厅
                break
        # print(f"[TPC_AGENT][DEBUG] 最终获取到 {len(restaurants_list)} 个附近餐厅")
        
        # 为本地特色餐厅增加优先级
        for restaurant in restaurants_list:
            cuisine = restaurant.get('cuisine', '')
            if cuisine in preferred_cuisines:
                restaurant['priority'] = 1  # 本地特色优先
            else:
                restaurant['priority'] = 0  # 普通餐厅
        
        # 按优先级排序
        restaurants_list.sort(key=lambda x: x.get('priority', 0), reverse=True)
        
        # 使用通用方法处理餐厅验证和规划
        return self._plan_meal_from_list(
            restaurants_list, meal_type, start_time, end_time, 
            current_location, preferences, budget_tracker, target_city
        )

    def _plan_meal_default(self, meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city):
        """
        默认餐饮规划方法
        
        Args:
            meal_type (str): 餐饮类型
            start_time (str): 开始时间
            end_time (str): 结束时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            target_city (str): 目标城市
            
        Returns:
            dict: 餐饮活动详情
        """
        # print(f"[TPC_AGENT][DEBUG] 使用默认方法规划餐饮: {meal_type}")
        # 获取附近的餐厅
        restaurants_list = self._get_nearby_restaurants(target_city, current_location, 10)
        print(f"[TPC_AGENT][DEBUG] 获取到 {len(restaurants_list)} 个附近餐厅")
        
        # 按距离排序
        restaurants_list = self._sort_restaurants_by_distance(restaurants_list, current_location)
        
        # 使用通用方法处理餐厅验证和规划
        return self._plan_meal_from_list(
            restaurants_list, meal_type, start_time, end_time, 
            current_location, preferences, budget_tracker, target_city
        )

    def _plan_meal_by_must_try(self, meal_type, start_time, end_time, current_location, preferences, budget_tracker, target_city, full_itinerary):
        """
        根据用户必吃餐厅列表规划餐饮
        
        Args:
            meal_type (str): 餐饮类型
            start_time (str): 开始时间
            end_time (str): 结束时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            target_city (str): 目标城市
            full_itinerary (dict): 完整行程参数
            
        Returns:
            dict: 餐饮活动详情
        """
        print(f"[TPC_AGENT][DEBUG] 根据用户必吃餐厅列表规划餐饮: {meal_type}")
        must_try_restaurants = preferences.dining_preferences.get('must_try', [])
        #print(f"[TPC_AGENT][DEBUG] 用户必吃餐厅列表: {must_try_restaurants}")
        if not must_try_restaurants:
            print("[TPC_AGENT][DEBUG] 必吃餐厅列表为空，返回 None")
            return None
        
        # 获取已访问的餐厅列表
        visited_restaurants = self.visited_restaurants
        #print(f"[TPC_AGENT][DEBUG] 已访问餐厅列表: {visited_restaurants}")
        
        # 过滤掉已访问的必吃餐厅
        available_must_try = [r for r in must_try_restaurants if r not in visited_restaurants]
        print(f"[TPC_AGENT][DEBUG] 可用的必吃餐厅: {available_must_try}")
        if not available_must_try:
            print("[TPC_AGENT][DEBUG] 没有可用的必吃餐厅，返回 None")
            return None
        
        # 获取这些餐厅的详细信息
        restaurants_list = []
        env = self.day_planner.tpc_agent.env
        for restaurant_name in available_must_try:
            #print(f"[TPC_AGENT][DEBUG] 查询餐厅详细信息: {restaurant_name}")
            result = env(f"restaurants_select('{target_city}', 'name', lambda x: x == '{restaurant_name}')")
            #print(f"[TPC_AGENT][DEBUG] restaurants_select('{target_city}', 'name', lambda x: x == '{restaurant_name}') 调用结果: success={result['success']}")
            if result["success"] and len(result["data"]) > 0:
                restaurant = result["data"].iloc[0].to_dict()
                restaurants_list.append(restaurant)
                #print(f"[TPC_AGENT][DEBUG] 成功获取餐厅信息: {restaurant.get('name', '')}")
            else:
                print(f"[TPC_AGENT][DEBUG] 未能获取餐厅 {restaurant_name} 的信息")
        
        #print(f"[TPC_AGENT][DEBUG] 获取到 {len(restaurants_list)} 个必吃餐厅的详细信息")
        # 使用通用方法处理餐厅验证和规划
        result = self._plan_meal_from_list(
            restaurants_list, meal_type, start_time, end_time, 
            current_location, preferences, budget_tracker, target_city
        )
        print(f"[TPC_AGENT][DEBUG] 必吃餐厅规划结果: {result}")
        return result

    def _filter_restaurants_by_excluded_cuisines(self, restaurants_list, exclude_cuisines):
        """
        根据排除的菜系筛选餐厅列表
        
        Args:
            restaurants_list (list): 餐厅列表
            exclude_cuisines (list): 要排除的菜系列表
            
        Returns:
            list: 筛选后的餐厅列表
        """
        # print(f"[TPC_AGENT][DEBUG] 筛选餐厅，排除菜系: {exclude_cuisines}")
        if not exclude_cuisines:
            return restaurants_list
        
        filtered_restaurants = []
        for restaurant in restaurants_list:
            cuisine = restaurant.get('cuisine', '')
            # 如果餐厅的菜系不包含要排除的菜系，则保留
            if not any(excluded in cuisine for excluded in exclude_cuisines):
                filtered_restaurants.append(restaurant)
        
        # print(f"[TPC_AGENT][DEBUG] 筛选后剩余 {len(filtered_restaurants)} 个餐厅")
        return filtered_restaurants

    def _filter_midnight_restaurants(self, restaurants_list):
        """
        过滤掉午夜营业的餐厅（营业时间跨越午夜，如16:00--02:00）
        因为官方判断函数对这类餐厅处理有问题，会导致判断错误
        
        Args:
            restaurants_list (list): 餐厅列表
            
        Returns:
            list: 过滤后的餐厅列表
        """
        # print(f"[TPC_AGENT][DEBUG] 过滤午夜营业的餐厅，原始餐厅数量: {len(restaurants_list)}")
        filtered_restaurants = []
        
        for restaurant in restaurants_list:
            # 获取餐厅的开放时间和结束时间
            open_time = restaurant.get('opentime', '09:00')
            close_time = restaurant.get('endtime', '21:00')
            
            # 检查营业时间是否跨越午夜（结束时间早于开始时间）
            open_hour = int(open_time.split(':')[0])
            close_hour = int(close_time.split(':')[0])
            
            # 如果结束时间小时数小于开始时间小时数，说明跨越了午夜
            if close_hour < open_hour:
                # print(f"[TPC_AGENT][DEBUG] 过滤掉午夜营业的餐厅: {restaurant.get('name', '')}, 营业时间: {open_time}--{close_time}")
                continue
            
            # 保留非午夜营业的餐厅
            filtered_restaurants.append(restaurant)
        
        # print(f"[TPC_AGENT][DEBUG] 过滤午夜餐厅后剩余数量: {len(filtered_restaurants)}")
        return filtered_restaurants

    def _sort_restaurants_by_distance(self, restaurants_list, current_location):
        """
        根据距离对餐厅列表进行排序
        
        Args:
            restaurants_list (list): 餐厅列表
            current_location (str): 当前位置
            
        Returns:
            list: 按距离排序后的餐厅列表
        """
        # print(f"[TPC_AGENT][DEBUG] 按距离排序餐厅列表，当前位置: {current_location}")
        # 使用环境接口获取餐厅与当前位置的距离
        env = self.day_planner.tpc_agent.env
        restaurants_with_distance = []
        
        # 获取目标城市
        target_city = self.day_planner.tpc_agent.target_city
        
        for restaurant in restaurants_list:
            restaurant_position = restaurant.get('position', restaurant.get('name', ''))
            if not restaurant_position:
                continue
                
            # 获取距离信息
            # 使用walk方式获取两点间的距离信息
            distance_result = env(f"goto('{target_city}', '{current_location}', '{restaurant_position}', '08:00', 'walk')")
            # print(f"[TPC_AGENT][DEBUG] distance('{current_location}', '{restaurant_position}') 调用结果: success={result['success']}")
            if distance_result["success"] and distance_result["data"] != "No solution":
                data_list = distance_result["data"] if isinstance(distance_result["data"], list) else [distance_result["data"]]
                option = data_list[0]
                if isinstance(option, dict) and 'distance' in option:
                    distance = option['distance']
                    restaurant['distance'] = distance
                    restaurants_with_distance.append(restaurant)
        
        # 按距离排序
        restaurants_with_distance.sort(key=lambda x: x.get('distance', float('inf')))
        # print(f"[TPC_AGENT][DEBUG] 按距离排序完成，排序后数量: {len(restaurants_with_distance)}")
        return restaurants_with_distance

    def _get_nearby_restaurants(self, city, location, topk, max_distance=3.0):
        """
        获取指定位置附近的餐厅列表
        
        Args:
            city (str): 城市名称
            location (str): 当前位置
            topk (int): 返回的餐厅数量
            max_distance (float): 最大距离（公里）
            
        Returns:
            list: 附近的餐厅列表
        """
        # 如果没有获取到足够数量的餐厅，扩大搜索范围
        distances = [max_distance, 50, 10, 20, 40]
        restaurants = []
        
        for dist in distances:
            #print(f"[TPC_AGENT][DEBUG] 调用env函数的参数: restaurants_nearby('{city}', '{location}', {topk}, {dist})")
            env = self.day_planner.tpc_agent.env
            result = env(f"restaurants_nearby('{city}', '{location}', {topk}, {dist})")
            #print(f"[TPC_AGENT][DEBUG] restaurants_nearby 调用结果: success={result['success']}")
            if result["success"] and hasattr(result["data"], 'iterrows'):
                for _, row in result["data"].iterrows():
                    restaurant_detail = row.to_dict()
                    # 避免重复添加相同的餐厅
                    if restaurant_detail not in restaurants:
                        restaurants.append(restaurant_detail)
                #print(f"[TPC_AGENT][DEBUG] 成功获取 {len(restaurants)} 个附近餐厅")
                # 如果获取到足够数量的餐厅，就停止扩大范围
                if len(restaurants) >= topk or len(restaurants) >= 3:
                    break
            else:
                # print("[TPC_AGENT][DEBUG] 获取附近餐厅失败或返回字符串")
                pass
        
        return restaurants
