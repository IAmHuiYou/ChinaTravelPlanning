class AttractionPlanner:
    """
    景点规划器
    负责根据时间、位置、偏好等条件规划合适的景点参观活动
    """

    def __init__(self, day_planner):
        """
        初始化景点规划器
        
        Args:
            day_planner (DayPlanner): 日行程规划器实例
        """
        self.day_planner = day_planner
        self.constraint_checker = day_planner.constraint_checker  # 获取约束检查器实例
        # 初始化市内交通规划器
        from .plan_city_transport import CityTransportPlanner
        self.city_transport_planner = CityTransportPlanner(day_planner)
        
        # 已访问的景点列表，用于避免重复访问
        self.visited_attractions = []

    def plan_attraction(self, start_time, current_location, target_duration, 
                       latest_start, preferences=None, budget_tracker=None, full_itinerary=None, 
                       lunch_scheduled=0, dinner_scheduled=0):
        """
        规划景点参观活动
        带时间窗约束的旅行商问题
        状态空间：已访问景点集合、当前位置、当前时间、剩余预算
        目标：覆盖所有必游景点，最小化总路径、尽可能多插入可选景点
        1.获取当前城市景点列表
        2.1去除UerPreferences中排除的景点
        2.2如果有景点类型偏好，调用llm，排除不符合或选出高优先级的景点
        3.依次选择分数最高的景点，列出activity，送入预算检查器中检查，直到找到符合要求的
        
        Args:
            start_time (str): 开始时间
            current_location (str): 当前位置
            target_duration (float): 目标游览时长
            latest_start (str): 最晚开始时间
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            full_itinerary (dict): 完整行程参数
            
        Returns:
            dict: 景点活动详情
        """
        import traceback
        # 获取调用栈信息
        caller_frame = traceback.extract_stack()[-2]
        caller_info = f"{caller_frame.filename}:{caller_frame.lineno} in {caller_frame.name}"
        #print(f"[TPC_AGENT][DEBUG] plan_attraction函数被调用，调用位置: {caller_info}")
        print(f"[TPC_AGENT][DEBUG] 开始规划景点，开始时间: {start_time}, 当前位置: {current_location}, 目标时长: {target_duration}")
        # 获取目标城市
        target_city = full_itinerary.get('target_city')
        #print(f"[TPC_AGENT][DEBUG] 目标城市: {target_city}")
        
        # 打印已访问的景点列表，避免重复访问
        #print(f"[TPC_AGENT][DEBUG] 已访问景点列表: {self.visited_attractions}")
        
        # 1. 获取距离最近的前20个景点
        attractions_list = self._get_nearby_attractions(target_city, current_location, 20, visited_attractions=self.visited_attractions)
        print(f"[TPC_AGENT][DEBUG] 获取到 {len(attractions_list)} 个附近景点")
        
        # 如果没有足够的景点，获取前40个
        if len(attractions_list) < 5:  # 假设少于5个时需要扩展
            attractions_list = self._get_nearby_attractions(target_city, current_location, 40, visited_attractions=self.visited_attractions)
        
        # 为景点添加优先级标记
        if preferences:
            attractions_list = self._mark_priorities(attractions_list, preferences)
        
        # 2.1 去除UserPreferences中排除的景点
        if preferences and preferences.attraction_constraints.get('exclude'):
            attractions_list = self._filter_excluded_attractions(
                attractions_list, preferences.attraction_constraints['exclude']
            )
        
        # 2.1 增加：如果UserPreferences中设置了free_only为True，则筛掉所有收费景点
        if preferences and preferences.attraction_constraints.get('free_only'):
            attractions_list = self._filter_paid_attractions(attractions_list)
        
        # 2.2 如果有景点类型偏好，排除不符合或选出高优先级的景点
        preferred_attractions = []
        if preferences:
            # 处理排除的景点类型
            if preferences.attraction_constraints.get('exclude_types'):
                attractions_list = self._filter_exclude_types(
                    attractions_list, preferences.attraction_constraints['exclude_types']
                )
            
            # 处理偏好的景点类型
            if preferences.attraction_constraints.get('preferred_types'):
                preferred_attractions = self._filter_preferred_types(
                    attractions_list, preferences.attraction_constraints['preferred_types'], target_city
                )
                
                # 如果preferred_attractions为空，尝试扩大搜索范围找到偏好类型的景点
                if not preferred_attractions and preferences.attraction_constraints['preferred_types']:
                    preferred_attractions = self._find_preferred_attractions_with_expanded_search(
                        target_city, current_location, preferences.attraction_constraints['preferred_types'], 
                        preferences, budget_tracker, full_itinerary, start_time, current_location, 
                        lunch_scheduled, dinner_scheduled)
                    
                    # 如果通过扩大搜索范围找到了偏好景点，则尝试规划这些景点
                    if preferred_attractions:
                        for attraction in preferred_attractions:
                            result = self._plan_single_attraction(
                                attraction, start_time, current_location, preferences, budget_tracker, 
                                full_itinerary, lunch_scheduled, dinner_scheduled)
                            
                            if result:
                                # 检查约束条件
                                time_check_passed = self.constraint_checker._check_time_constraints(
                                    result, preferences, start_time)
                                
                                budget_check_passed = True
                                if budget_tracker:
                                    budget_check_passed = self.constraint_checker._check_budget_constraints(
                                        result, budget_tracker)
                                    
                                type_check_passed = self.constraint_checker._check_type_constraints(
                                    result, preferences)
                                
                                if time_check_passed and budget_check_passed and type_check_passed:
                                    # 成功规划偏好景点，将其加入已访问列表并返回
                                    attraction_name = attraction.get('name', '')
                                    if attraction_name and attraction_name not in self.visited_attractions:
                                        self.visited_attractions.append(attraction_name)
                                    
                                    # 成功规划偏好景点后，移除UserPreferences中的景点类型偏好，避免重复规划
                                    if hasattr(preferences, 'attraction_constraints') and 'preferred_types' in preferences.attraction_constraints:
                                        print(f"[TPC_AGENT][DEBUG] 成功规划偏好景点 {attraction_name}，移除偏好类型 {preferences.attraction_constraints['preferred_types']}")
                                        preferences.attraction_constraints['preferred_types'] = []
                                    
                                    return result
        
        # 如果经过2.1，2.2筛选后的景点数量小于5的话也补充一些新景点进来
        if len(attractions_list) < 5:
            # 获取城市所有景点作为补充
            all_city_attractions = self._get_city_attractions(target_city)
            # 从所有景点中添加未包含在当前列表中的景点
            current_names = {attraction.get('name', '') for attraction in attractions_list}
            for attraction in all_city_attractions:
                attraction_name = attraction.get('name', '')
                if attraction_name not in current_names and attraction_name not in self.visited_attractions:
                    attractions_list.append(attraction)
                    current_names.add(attraction_name)
                    # 补充到5个为止
                    if len(attractions_list) >= 5:
                        break
        
        # 对筛选后的列表按优先级排序，然后从最高的开始检查预算和时间约束
        if preferences:
            # 重新计算优先级分数，包含距离因素
            for i, attraction in enumerate(attractions_list):
                # 使用距离排名(i+1)来计算优先级分数
                priority_score = self.constraint_checker.calculate_priority_score(
                    attraction, preferences, distance_rank=i+1)
                attraction['priority'] = priority_score
            
            # 按优先级降序排序
            attractions_list.sort(key=lambda x: x.get('priority', 0), reverse=True)
            
            # 从最高优先级开始检查约束条件
            for attraction in attractions_list:
                # 规划景点活动，包括时间、交通等信息
                planned_activity = self._plan_single_attraction(
                    attraction, start_time, current_location, preferences, budget_tracker, full_itinerary, lunch_scheduled, dinner_scheduled)
                
                # 检查景点结束时间是否超过午餐或晚餐时间
                if planned_activity:
                    # 检查时间约束
                    time_check_passed = self.constraint_checker._check_time_constraints(
                        planned_activity, preferences, start_time)
                    
                    # 检查预算约束
                    budget_check_passed = True
                    if budget_tracker:
                        budget_check_passed = self.constraint_checker._check_budget_constraints(
                            planned_activity, budget_tracker)
                    
                    # 检查类型约束
                    type_check_passed = self.constraint_checker._check_type_constraints(
                        planned_activity, preferences)
                    
                    if time_check_passed and budget_check_passed and type_check_passed:
                        # 找到第一个满足约束条件的景点
                        # 将新景点加入已访问列表
                        attraction_name = attraction.get('name', '')
                        if attraction_name and attraction_name not in self.visited_attractions:
                            self.visited_attractions.append(attraction_name)
                            # print(f"[TPC_AGENT][DEBUG] 将景点 {attraction_name} 添加到已访问列表")
                        # print(f"[TPC_AGENT][DEBUG] 成功规划景点: {attraction.get('name')}")
                        return planned_activity
        
        # 如果没有找到满足条件的景点，返回第一个景点（备选方案）
        if attractions_list:
            result = self._plan_single_attraction(
                attractions_list[0], start_time, current_location, preferences, budget_tracker, full_itinerary, lunch_scheduled, dinner_scheduled)
            # 检查备选方案是否满足时间约束
            if result:
                # 将新景点加入已访问列表
                attraction_name = attractions_list[0].get('name', '')
                if attraction_name and attraction_name not in self.visited_attractions:
                    self.visited_attractions.append(attraction_name)
                    # print(f"[TPC_AGENT][DEBUG] 将景点 {attraction_name} 添加到已访问列表")
            # print(f"[TPC_AGENT][DEBUG] 备选方案景点: {attractions_list[0].get('name')}")
            return result

    def _plan_single_attraction(self, attraction, start_time, current_location, preferences, budget_tracker, full_itinerary, lunch_scheduled=0, dinner_scheduled=0):
        """
        规划单个景点活动，包括时间、交通等信息，按照output_schema格式组织结果
        
        Args:
            attraction (dict): 景点信息
            start_time (str): 开始时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            full_itinerary (dict): 完整行程参数
            
        Returns:
            dict: 规划好的景点活动详情，符合output_schema格式
        """
        print(f"[TPC_AGENT][DEBUG] 开始规划单个景点: {attraction.get('name')}")
        # 获取景点名称和位置
        attraction_name = attraction.get('name', '')
        target_city = full_itinerary.get('target_city', '')
        
        # 检查景点是否已关闭（开放时间是00:00-00:00）
        open_time = attraction.get('opentime', '')
        end_time = attraction.get('endtime', '')
        if open_time == '00:00' and end_time == '00:00':
            #print(f"[TPC_AGENT][DEBUG] 景点 {attraction_name} 已关闭（开放时间: [{open_time} -- {end_time}]），放弃该景点")
            return None
        
        # 检查景点在开始时间是否开放
        attraction_id = attraction.get('id', 0)
        env = self.day_planner.tpc_agent.env
        open_result = env(f"attractions_id_is_open('{target_city}', {attraction_id}, '{start_time}')")
        if not open_result["success"] or not open_result["data"]:
            #print(f"[TPC_AGENT][DEBUG] 景点 {attraction_name} 在 {start_time} 未开放，放弃该景点")
            return None
        
        # 计算活动持续时间
        duration = 2.0  # 默认持续时间（小时）
        
        # 检查是否有用户设置的景点停留时间要求
        if preferences:
            attraction_duration_ranges = preferences.time_preferences.get('attraction_duration_ranges', {})
            if attraction_name in attraction_duration_ranges:
                # 使用用户设置的最小停留时间（转换为小时）
                min_duration_minutes = attraction_duration_ranges[attraction_name][0]
                duration = min_duration_minutes / 60.0
            else:
                # 如果没有用户设置，则使用景点推荐的最小游览时间
                recommend_min_time = attraction.get('recommendmintime', 0)
                if recommend_min_time > 0:
                    duration = recommend_min_time
        
        # 计算结束时间
        from .tools.time import TimeTools
        time_tools = TimeTools()
        end_time = time_tools.add_time(start_time, duration)
        #print(f"[TPC_AGENT][DEBUG] 景点 {attraction_name} 预计从 {start_time} 到 {end_time}, 持续时间: {duration} 小时")
        
        # 检查景点在结束时间是否仍然开放
        open_result_end = env(f"attractions_id_is_open('{target_city}', {attraction_id}, '{end_time}')")
        if not open_result_end["success"] or not open_result_end["data"]:
            #print(f"[TPC_AGENT][DEBUG] 景点 {attraction_name} 在 {end_time} 未开放，调整结束时间")
            # 如果结束时间不开放，尝试找到一个合适的结束时间
            # 这里简化处理，直接返回None
            return None
        
        # 检查景点结束时间是否与用餐时间冲突
        if self._conflicts_with_meal_time(end_time, lunch_scheduled, dinner_scheduled):
            #print(f"[TPC_AGENT][DEBUG] 景点 {attraction_name} 结束时间 {end_time} 与用餐时间冲突，放弃该景点")
            return None
        
        # 规划从当前位置到景点的交通方式
        transport_info = []
        if current_location != attraction_name:
            # print(f"[TPC_AGENT][DEBUG] 规划从 {current_location} 到 {attraction_name} 的交通")
            # 使用市内交通规划器计算交通方式
            best_transport = self.city_transport_planner.plan_transport(
                self.day_planner.tpc_agent.env,
                target_city,
                current_location,
                attraction_name,
                start_time,
                preferences
            )
            
            # 如果成功计算出交通方式，则添加到交通信息中
            if best_transport:
                # print(f"[TPC_AGENT][DEBUG] 成功规划交通方式: {best_transport['mode']}")
                # 检查是否包含完整的交通链信息
                if 'transports' in best_transport:
                    # 使用完整的交通链信息
                    for transport in best_transport['transports']:
                        transport_item = {
                            "start": transport['start'],
                            "end": transport['end'],
                            "mode": transport['mode'],
                            "start_time": transport['start_time'],
                            "end_time": transport['end_time'],
                            "price": transport.get('price', transport.get('cost', 0)),
                            "cost": transport['cost'],
                            "distance": transport['distance'],
                        }
                        
                        # 根据交通方式设置相应的数量字段
                        if transport['mode'] == 'taxi':
                            transport_item['cars'] = transport.get('cars', 1)
                        else:
                            transport_item['tickets'] = transport.get('tickets', 1)
                            
                        transport_info.append(transport_item)
                else:
                    # 确保交通信息格式符合output_schema要求
                    transport_item = {
                        "start": best_transport['start'],
                        "end": best_transport['end'],
                        "mode": best_transport['mode'],
                        "start_time": best_transport['start_time'],
                        "end_time": best_transport['end_time'],
                        "price": best_transport['price'],
                        "cost": best_transport['cost'],
                        "distance": best_transport['distance'],
                    }
                    
                    # 根据交通方式设置相应的数量字段
                    if best_transport['mode'] == 'taxi':
                        transport_item['cars'] = best_transport.get('cars', 1)
                    else:
                        transport_item['tickets'] = best_transport.get('tickets', 1)
                        
                    transport_info.append(transport_item)
                
                # 更新实际的开始时间（包含交通时间）
                start_time = best_transport['start_time']
                # 获取交通结束时间
                transport_end_time = best_transport['end_time']
                # 重新计算景点结束时间（从到达景点开始计算）
                end_time = time_tools.add_time(transport_end_time, duration)
                #print(f"[TPC_AGENT][DEBUG] 包含交通后的时间: 从 {start_time} 到 {end_time}")
                
                # 检查交通结束时间是否晚于原定景点开始时间
                # 如果是，则将景点开始时间调整为交通结束时间
                from datetime import datetime
                original_start_time_obj = datetime.strptime(start_time, "%H:%M")
                transport_end_time_obj = datetime.strptime(transport_end_time, "%H:%M")
                
                if transport_end_time_obj > original_start_time_obj:
                    # 交通结束时间晚于原定景点开始时间，需要调整
                    start_time = transport_end_time
                    # 重新计算景点结束时间（从实际开始时间计算）
                    end_time = time_tools.add_time(start_time, duration)
                    #print(f"[TPC_AGENT][DEBUG] 交通结束时间晚于原定开始时间，调整景点开始时间为: {start_time}")
                
                # 再次检查景点在调整后的开始时间是否开放
                open_result_adjusted = env(f"attractions_id_is_open('{target_city}', {attraction_id}, '{start_time}')")
                if not open_result_adjusted["success"] or not open_result_adjusted["data"]:
                    #print(f"[TPC_AGENT][DEBUG] 景点 {attraction_name} 在调整后的开始时间 {start_time} 未开放，放弃该景点")
                    return None
                
                # 再次检查景点在调整后的结束时间是否开放
                open_result_end_adjusted = env(f"attractions_id_is_open('{target_city}', {attraction_id}, '{end_time}')")
                if not open_result_end_adjusted["success"] or not open_result_end_adjusted["data"]:
                    #print(f"[TPC_AGENT][DEBUG] 景点 {attraction_name} 在调整后的结束时间 {end_time} 未开放，放弃该景点")
                    return None
                
                # 再次检查调整后的景点结束时间是否与用餐时间冲突
                if self._conflicts_with_meal_time(end_time, lunch_scheduled, dinner_scheduled):
                    #print(f"[TPC_AGENT][DEBUG] 景点 {attraction_name} 调整后结束时间 {end_time} 与用餐时间冲突，放弃该景点")
                    return None
        
        # 创建活动对象，符合output_schema格式
        activity = {
            "type": "attraction",
            "start_time": start_time,
            "end_time": end_time,
            "price": attraction.get('price', 0),
            "cost": attraction.get('price', 0) * full_itinerary.get("people_number", 1),
            "tickets": full_itinerary.get("people_number", 1),
            "position": attraction_name,
            "transports": transport_info
        }
        # print(f"[TPC_AGENT][DEBUG] 景点活动创建完成: {activity}")
        
        # 如果有预算跟踪器，更新预算（包含交通费用）
        if budget_tracker:
            activity_cost = attraction.get('price', 0)
            # 加上交通费用
            transport_cost = sum(t['cost'] for t in transport_info)
            total_cost = activity_cost + transport_cost
            # print(f"[TPC_AGENT][DEBUG] 景点花费: {activity_cost}, 交通花费: {transport_cost}, 总花费: {total_cost}")
            budget_tracker.update_budget(total_cost)
        
        return activity

    def _conflicts_with_meal_time(self, end_time, lunch_scheduled=0, dinner_scheduled=0):
        """
        检查景点结束时间是否与用餐时间冲突
        
        Args:
            end_time (str): 景点结束时间
            lunch_scheduled (int): 午餐是否已安排 (1=已安排, 0=未安排)
            dinner_scheduled (int): 晚餐是否已安排 (1=已安排, 0=未安排)
            
        Returns:
            bool: 是否与用餐时间冲突
        """
        from datetime import datetime
        
        # 检查上午景点是否在13:00之前结束
        end_time_obj = datetime.strptime(end_time, "%H:%M")
        lunch_time_obj = datetime.strptime('13:00', "%H:%M")
        if end_time_obj > lunch_time_obj:
            # 检查是否已经安排了午餐
            if lunch_scheduled == 1:
                return False  # 已经安排午餐，不冲突
            return True
            
        # 检查下午景点是否在19:00之前结束
        dinner_time_obj = datetime.strptime('19:00', "%H:%M")
        if end_time_obj > dinner_time_obj:
            # 检查是否已经安排了晚餐
            if dinner_scheduled == 1:
                return False  # 已经安排晚餐，不冲突
            return True
                
        return False

    def _mark_priorities(self, attractions_list, preferences):
        """
        为景点标记优先级
        
        Args:
            attractions_list (list): 景点列表
            preferences (UserPreferences): 用户偏好设置
            
        Returns:
            list: 带有优先级标记的景点列表
        """
        # print("[TPC_AGENT][DEBUG] 为景点标记优先级")
        # 必去景点设置最高优先级
        must_visit = preferences.attraction_constraints.get('must_visit', [])
        for attraction in attractions_list:
            attraction_name = attraction.get('name', '')
            if attraction_name in must_visit:
                attraction['priority'] = 999  # 最高优先级
            else:
                attraction['priority'] = 0  # 默认优先级
        
        # 偏好类型景点设置中等优先级
        preferred_types = preferences.attraction_constraints.get('preferred_types', [])
        for attraction in attractions_list:
            attraction_type = attraction.get('type', '')
            if attraction_type in preferred_types and attraction.get('priority', 0) < 999:
                attraction['priority'] = max(attraction.get('priority', 0), 100)
        
        return attractions_list

    def _get_city_attractions(self, city):
        """
        获取指定城市的景点列表
        
        Args:
            city (str): 城市名称
            
        Returns:
            list: 景点列表
        """
        # print(f"[TPC_AGENT][DEBUG] 获取城市 {city} 的所有景点")
        # 使用环境API获取景点数据
        env = self.day_planner.tpc_agent.env
        result = env(f"attractions_keys('{city}')")
        #print(f"[TPC_AGENT][DEBUG] attractions_keys 调用结果: success={result['success']}")
        
        if result["success"]:
            # 获取景点详细信息
            attractions = []
            for attraction_key, attraction_type in result["data"]:
                # 获取具体景点信息
                detail_result = env(f"attractions_select('{city}', 'name', lambda x: x == '{attraction_key}')")
                #print(f"[TPC_AGENT][DEBUG] attractions_select('{city}', 'name', lambda x: x == '{attraction_key}') 调用结果: success={detail_result['success']}")
                if detail_result["success"] and len(detail_result["data"]) > 0:
                    attraction_detail = detail_result["data"].iloc[0].to_dict()
                    attraction_detail['type'] = attraction_type
                    attractions.append(attraction_detail)
            # print(f"[TPC_AGENT][DEBUG] 成功获取 {len(attractions)} 个城市景点")
            return attractions
        # print("[TPC_AGENT][DEBUG] 获取城市景点失败")
        return []

    def _get_nearby_attractions(self, city, location, topk, max_distance=5.0, visited_attractions=None):
        """
        获取指定位置附近的景点列表
        
        Args:
            city (str): 城市名称
            location (str): 当前位置
            topk (int): 返回的景点数量
            max_distance (float): 最大距离（公里）
            visited_attractions (list): 已访问的景点列表
            
        Returns:
            list: 附近的景点列表
        """
        # print(f"[TPC_AGENT][DEBUG] 获取 {city} 市 {location} 附近的 {topk} 个景点，最大距离: {max_distance} 公里")
        # 使用环境API获取附近景点数据
        env = self.day_planner.tpc_agent.env
        
        # 尝试不同的max_distance值，直到获取到足够的景点（至少5个）
        distances_to_try = [max_distance, 20.0, 40.0]
        for distance in distances_to_try:
            command = f"attractions_nearby('{city}', '{location}', {topk}, {distance})"
            #print(f"[TPC_AGENT][DEBUG] 调用景点env函数: {command}")
            result = env(command)
            # print(f"[TPC_AGENT][DEBUG] attractions_nearby 调用结果: success={result['success']}")
            if result["success"] and hasattr(result["data"], 'iterrows'):
                attractions = []
                for _, row in result["data"].iterrows():
                    attraction_detail = row.to_dict()
                    # 检查景点是否已访问
                    if visited_attractions is None or attraction_detail.get('name', '') not in visited_attractions:
                        attractions.append(attraction_detail)
                # print(f"[TPC_AGENT][DEBUG] 成功获取 {len(attractions)} 个附近景点")
                # 如果获取到足够数量的景点（至少5个），则返回结果
                if len(attractions) >= 5:
                    return attractions
                # 如果是最后一次尝试，也返回结果（即使不足5个）
                if distance == 40.0:
                    return attractions
        # print("[TPC_AGENT][DEBUG] 获取附近景点失败或返回字符串")
        return []

    def _filter_excluded_attractions(self, attractions_list, exclude_list):
        """
        过滤掉用户排除的景点
        
        Args:
            attractions_list (list): 景点列表
            exclude_list (list): 排除的景点名称列表
            
        Returns:
            list: 过滤后的景点列表
        """
        print(f"[TPC_AGENT][DEBUG] 过滤排除的景点: {exclude_list}")
        if not exclude_list:
            return attractions_list
            
        filtered_attractions = []
        for attraction in attractions_list:
            attraction_name = attraction.get('name', '')
            # 检查景点名是否包含排除列表中的关键词
            excluded = False
            for exclude_name in exclude_list:
                if exclude_name in attraction_name:
                    excluded = True
                    break
            if not excluded:
                filtered_attractions.append(attraction)
                
        # print(f"[TPC_AGENT][DEBUG] 过滤后剩余 {len(filtered_attractions)} 个景点")
        return filtered_attractions

    def _filter_paid_attractions(self, attractions_list):
        """
        过滤掉收费景点，只保留免费景点
        
        Args:
            attractions_list (list): 景点列表
            
        Returns:
            list: 过滤后的免费景点列表
        """
        print("[TPC_AGENT][DEBUG] 过滤掉收费景点，只保留免费景点")
        if not attractions_list:
            return attractions_list
            
        free_attractions = []
        for attraction in attractions_list:
            # 获取景点价格，如果价格为0或不存在，则认为是免费景点
            price = attraction.get('price', 0)
            if price == 0:
                free_attractions.append(attraction)
                
        # print(f"[TPC_AGENT][DEBUG] 过滤后剩余 {len(free_attractions)} 个免费景点")
        return free_attractions

    def _filter_exclude_types(self, attractions_list, exclude_types):
        """
        根据排除的景点类型过滤景点列表
        
        Args:
            attractions_list (list): 景点列表
            exclude_types (list): 排除的景点类型列表
            
        Returns:
            list: 过滤后的景点列表
        """
        print(f"[TPC_AGENT][DEBUG] 过滤排除的景点类型: {exclude_types}")
        # 直接根据类型进行筛选，排除指定类型的景点
        if not exclude_types:
            return attractions_list
            
        filtered_attractions = []
        for attraction in attractions_list:
            attraction_type = attraction.get('type', '')
            # 如果景点类型不在排除列表中，则保留该景点
            if attraction_type not in exclude_types:
                filtered_attractions.append(attraction)
                
        # print(f"[TPC_AGENT][DEBUG] 类型过滤后剩余 {len(filtered_attractions)} 个景点")
        return filtered_attractions

    def _filter_preferred_types(self, attractions_list, preferred_types, target_city):
        """
        根据偏好的景点类型筛选景点列表，将指定类型的景点形成优先列表返回
        
        Args:
            attractions_list (list): 景点列表
            preferred_types (list): 偏好的景点类型列表
            target_city (str): 目标城市
            
        Returns:
            list: 偏好类型景点的优先列表
        """
        print(f"[TPC_AGENT][DEBUG] 筛选偏好的景点类型: {preferred_types}")
        # 直接根据类型进行筛选，将指定类型的景点形成优先列表返回
        if not preferred_types:
            return []
            
        preferred_attractions = []
        for attraction in attractions_list:
            attraction_type = attraction.get('type', '')
            # 如果景点类型在偏好列表中，则加入优先列表
            if attraction_type in preferred_types:
                preferred_attractions.append(attraction)

                
                print(f"[TPC_AGENT][DEBUG] 从城市所有景点中筛选出 {len(preferred_attractions)} 个偏好类型景点")
                
        return preferred_attractions
    
    def _find_preferred_attractions_with_expanded_search(self, target_city, current_location, preferred_types, 
                                                        preferences, budget_tracker, full_itinerary, 
                                                        start_time, current_location_for_planning,
                                                        lunch_scheduled, dinner_scheduled):
        """
        通过扩大搜索范围来查找偏好类型的景点
        
        Args:
            target_city (str): 目标城市
            current_location (str): 当前位置
            preferred_types (list): 偏好的景点类型列表
            preferences (UserPreferences): 用户偏好
            budget_tracker (BudgetTracker): 预算跟踪器
            full_itinerary (dict): 完整行程参数
            start_time (str): 开始时间
            current_location_for_planning (str): 用于规划的位置
            lunch_scheduled (int): 午餐是否已安排
            dinner_scheduled (int): 晚餐是否已安排
            
        Returns:
            list: 找到的偏好类型景点列表
        """
        print(f"[TPC_AGENT][DEBUG] 扩大搜索范围查找偏好类型景点: {preferred_types}")
        preferred_attractions = []
        
        # 按照文档描述的两步法获取城市景点
        env = self.day_planner.tpc_agent.env
        
        # 第1步：获取可用的景点类型列表
        type_list_result = env(f"attractions_types('{target_city}')")
        if type_list_result["success"]:
            type_list = type_list_result["data"]
            print(f"[TPC_AGENT][DEBUG] 获取到城市 {target_city} 的景点类型列表: {type_list}")
            
            # 获取所有偏好类型的景点
            all_attractions = []
            for attraction_type in type_list:
                # 只获取偏好类型的景点
                if attraction_type in preferred_types:
                    attractions_result = env(f"attractions_select('{target_city}', 'type', lambda x: x == '{attraction_type}')")
                    if attractions_result["success"]:
                        for _, row in attractions_result["data"].iterrows():
                            # 构造景点对象
                            attraction_detail = row.to_dict()
                            # 避免重复添加景点
                            if attraction_detail not in all_attractions:
                                all_attractions.append(attraction_detail)
            
            print(f"[TPC_AGENT][DEBUG] 获取到城市 {target_city} 的所有偏好类型景点共 {len(all_attractions)} 个")
            
            # 调试输出：显示所有获取到的景点及其类型
            for i, attraction in enumerate(all_attractions):
                attraction_name = attraction.get('name', '未知名称')
                attraction_type = attraction.get('type', '未知类型')
                print(f"[TPC_AGENT][DEBUG] 景点 {i+1}: {attraction_name}, 类型: {attraction_type}")
            
            # 筛选偏好类型景点
            temp_preferred = []
            for attraction in all_attractions:
                attraction_type = attraction.get('type', '')
                if attraction_type in preferred_types:
                    temp_preferred.append(attraction)
            
            print(f"[TPC_AGENT][DEBUG] 从 {len(all_attractions)} 个景点中筛选出 {len(temp_preferred)} 个偏好类型景点")
            
            if temp_preferred:
                print(f"[TPC_AGENT][DEBUG] 在城市所有景点中找到 {len(temp_preferred)} 个偏好类型景点")
                # 尝试规划这些景点
                for attraction in temp_preferred:
                    planned_activity = self._plan_single_attraction(
                        attraction, start_time, current_location_for_planning, 
                        preferences, budget_tracker, full_itinerary, lunch_scheduled, dinner_scheduled)
                    
                    if planned_activity:
                        # 检查时间约束
                        time_check_passed = self.constraint_checker._check_time_constraints(
                            planned_activity, preferences, start_time)
                        
                        # 检查预算约束
                        budget_check_passed = True
                        if budget_tracker:
                            budget_check_passed = self.constraint_checker._check_budget_constraints(
                                planned_activity, budget_tracker)
                        
                        # 检查类型约束
                        type_check_passed = self.constraint_checker._check_type_constraints(
                            planned_activity, preferences)
                        
                        if time_check_passed and budget_check_passed and type_check_passed:
                            # 成功规划，将该景点加入偏好列表并返回
                            preferred_attractions.append(attraction)
                            attraction_name = attraction.get('name', '')
                            if attraction_name and attraction_name not in self.visited_attractions:
                                self.visited_attractions.append(attraction_name)
                            print(f"[TPC_AGENT][DEBUG] 成功规划偏好景点: {attraction_name}")
                            # 成功规划偏好景点后，直接返回包含该景点的列表
                            return [attraction]  # 只返回成功规划的那一个景点
        
        return preferred_attractions  # 如果没有成功规划任何偏好景点，则返回空列表
