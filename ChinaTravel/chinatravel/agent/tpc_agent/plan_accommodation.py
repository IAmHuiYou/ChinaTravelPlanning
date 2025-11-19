class AccommodationPlanner:
    """
    住宿规划器
    负责根据用户偏好、预算和位置等条件规划合适的住宿
    """

    def __init__(self, day_planner):
        """
        初始化住宿规划器
        
        Args:
            day_planner (DayPlanner): 日行程规划器实例
        """
        self.day_planner = day_planner
        # 初始化市内交通规划器
        from .plan_city_transport import CityTransportPlanner
        self.city_transport_planner = CityTransportPlanner(day_planner)

    def plan_accommodation(self, check_in_time, current_location, 
                          preferences=None, budget_tracker=None, full_itinerary=None):
        """
        规划住宿活动
        
        住宿算法：
        'preferred_areas': [],  # 偏好区域 ['春熙路', '宽窄巷子']
        'facilities': [],
        # 必需设施 [停车场，免费停车，桑拿，多功能厅，泳池，机器人服务，窗外好景，Boss推荐，儿童乐园，充电桩，管家服务，SPA，智能马桶，棋牌室，洗衣房，空调，私人泳池，智能客控，24小时前台，别墅，动人夜景，历史名宅，园林建筑，提前入园，行政酒廊，钓鱼，日光浴场，网红泳池]
        'hotel_type': None,  # 酒店类型 ('单床房，双床房，山景房，江河景房，家庭房，影音房，情侣房，电竞房，湖景房，民宿'，公寓)

        'preferred_hotels': [],  # 偏好酒店列表
        'exclude_hotels': [],  # 排除酒店列表

        'location_radius': {},  # 位置半径约束
        'preferred_landmarks': [],  # 偏好地标周边
        'max_distance_to_landmark': None,  # 距离地标最远距离(km)
        对以上偏好中不为空的，调用keys(city: str) (获取键值)

        返回该城市住宿数据的(键名, 类型)列表。
        示例：accommodation.keys("上海")
        select(city: str, key: str, func: Callable) (筛选)
        返回一个DataFrame，包含通过指定键和指定函数过滤后的数据。
        示例：accommodation.select("上海", "name", lambda x: x == "桔子水晶上海外滩豫园酒店")
        nearby(city: str, point: str, topk: int, dist: float) (附近搜索)
        返回指定位置指定距离范围内的前K个住宿。
        示例：accommodation.nearby("上海", "上海迪士尼度假区", 5, 5)三个函数进行筛选，
        如果用户有预算限制，则选出预算内的符合偏好的离游客当前位置最近的酒店。
        酒店数据结构：id,name,lat,lon,price,cuisine,opentime,endtime,recommendedfood
        0,鹤鸣茶社(人民公园店),30.65688,104.0585999,45.0,茶馆/茶室,08:00,22:00
        
        Args:
            check_in_time (str): 入住时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            full_itinerary (dict): 完整行程参数
            
        Returns:
            dict: 住宿活动详情
        """
        print(f"[TPC_AGENT][DEBUG] 开始规划住宿，入住时间: {check_in_time}, 当前位置: {current_location}")
        
        # 获取目标城市
        target_city = full_itinerary.get('target_city')
        print(f"[TPC_AGENT][DEBUG] 目标城市: {target_city}")
        
        # 1. 获取附近的住宿列表
        accommodations_list = self._get_nearby_accommodations(target_city, current_location, 20)
        #print(f"[TPC_AGENT][DEBUG] 找到 {len(accommodations_list)} 个附近的住宿")
        
        # 如果没有足够的住宿，获取更多
        if len(accommodations_list) < 5:
           # print(f"[TPC_AGENT][DEBUG] 附近住宿不足5个，扩大搜索范围")
            accommodations_list = self._get_nearby_accommodations(target_city, current_location, 40)
           # print(f"[TPC_AGENT][DEBUG] 扩大搜索后找到 {len(accommodations_list)} 个住宿")
        
        # 2. 根据用户偏好筛选住宿
        if preferences:
            print(f"[TPC_AGENT][DEBUG] 根据用户偏好筛选住宿")
            # 处理排除的酒店
            if preferences.accommodation_preferences.get('exclude_hotels'):
                print(f"[TPC_AGENT][DEBUG] 排除酒店: {preferences.accommodation_preferences['exclude_hotels']}")
                accommodations_list = self._filter_excluded_hotels(
                    accommodations_list, preferences.accommodation_preferences['exclude_hotels']
                )
                #print(f"[TPC_AGENT][DEBUG] 排除后剩余 {len(accommodations_list)} 个住宿")
            
            # 处理偏好的酒店
            preferred_hotels = []
            if preferences.accommodation_preferences.get('preferred_hotels'):
                print(f"[TPC_AGENT][DEBUG] 偏好酒店: {preferences.accommodation_preferences['preferred_hotels']}")
                preferred_hotels = self._filter_preferred_hotels(
                    accommodations_list, preferences.accommodation_preferences['preferred_hotels']
                )
              #  print(f"[TPC_AGENT][DEBUG] 找到 {len(preferred_hotels)} 个偏好酒店")
            
            # 如果有偏好的酒店，优先考虑它们
            if preferred_hotels:
                accommodations_list = preferred_hotels + [
                    acc for acc in accommodations_list if acc not in preferred_hotels
                ]
               # print(f"[TPC_AGENT][DEBUG] 优先考虑偏好酒店后，共有 {len(accommodations_list)} 个住宿")
            
            # 处理偏好的区域
            if preferences.accommodation_preferences.get('preferred_areas'):
                print(f"[TPC_AGENT][DEBUG] 偏好区域: {preferences.accommodation_preferences['preferred_areas']}")
                accommodations_list = self._filter_preferred_areas(
                    accommodations_list, preferences.accommodation_preferences['preferred_areas'], target_city
                )
                print(f"[TPC_AGENT][DEBUG] 区域筛选后剩余 {len(accommodations_list)} 个住宿")
            
            # 处理酒店类型偏好
            if preferences.accommodation_preferences.get('hotel_type'):
                print(f"[TPC_AGENT][DEBUG] 酒店类型偏好: {preferences.accommodation_preferences['hotel_type']}")
                accommodations_list = self._filter_hotel_type(
                    accommodations_list, preferences.accommodation_preferences['hotel_type']
                )
                #print(f"[TPC_AGENT][DEBUG] 类型筛选后剩余 {len(accommodations_list)} 个住宿")
            
            # 处理设施偏好
            if preferences.accommodation_preferences.get('facilities'):
                print(f"[TPC_AGENT][DEBUG] 设施偏好: {preferences.accommodation_preferences['facilities']}")
                accommodations_list = self._filter_facilities(
                    accommodations_list, preferences.accommodation_preferences['facilities']
                )
             #   print(f"[TPC_AGENT][DEBUG] 设施筛选后剩余 {len(accommodations_list)} 个住宿")
            
            # 处理地标偏好
            if preferences.accommodation_preferences.get('preferred_landmarks'):
               # print(f"[TPC_AGENT][DEBUG] 偏好地标: {preferences.accommodation_preferences['preferred_landmarks']}")
                accommodations_list = self._filter_preferred_landmarks(
                    accommodations_list, 
                    target_city,
                    preferences.accommodation_preferences['preferred_landmarks'],
                    preferences.accommodation_preferences.get('max_distance_to_landmark', 5.0)
                )
                print(f"[TPC_AGENT][DEBUG] 地标筛选后剩余 {len(accommodations_list)} 个住宿")
        
        # 3. 根据预算筛选住宿
        if budget_tracker and preferences:
            accommodation_budget = preferences.budget_constraint.get('accommodation_budget')
            if accommodation_budget is not None:
                print(f"[TPC_AGENT][DEBUG] 根据预算筛选住宿，预算: {accommodation_budget}")
                accommodations_list = self._filter_by_budget(accommodations_list, accommodation_budget)
                print(f"[TPC_AGENT][DEBUG] 预算筛选后剩余 {len(accommodations_list)} 个住宿")
        
        # 4. 按距离和偏好排序，选择最佳住宿
        if accommodations_list:
            print(f"[TPC_AGENT][DEBUG] 选择最佳住宿")
            # 使用高级选择方法选择最佳住宿
            best_accommodation = self._select_best_accommodation_advanced(
                accommodations_list, target_city, current_location, preferences, full_itinerary)
            
            if best_accommodation:
                print(f"[TPC_AGENT][DEBUG] 选中最佳住宿: {best_accommodation.get('name', '未知')}")
                # 规划住宿活动
                result = self._plan_single_accommodation(
                    best_accommodation, check_in_time, current_location, preferences, budget_tracker, full_itinerary)
                print(f"[TPC_AGENT][DEBUG] 住宿规划完成")
                return result
            else:
                print(f"[TPC_AGENT][DEBUG] 未能选择到合适的住宿")
        
        # 如果没有找到合适的住宿，尝试扩大范围获取当前位置附近的所有住宿
        if not accommodations_list:
          #  print(f"[TPC_AGENT][DEBUG] 未找到附近住宿，尝试扩大范围获取当前位置附近的所有住宿")
            all_accommodations = self._get_nearby_accommodations(target_city, current_location, 50, 10.0)
         #   print(f"[TPC_AGENT][DEBUG] 扩大范围后附近住宿数量: {len(all_accommodations)}")
            if all_accommodations:
                best_accommodation = self._select_best_accommodation_advanced(
                    all_accommodations, target_city, current_location, preferences, full_itinerary)
                if best_accommodation:
           #         print(f"[TPC_AGENT][DEBUG] 选中最佳住宿: {best_accommodation.get('name', '未知')}")
                    result = self._plan_single_accommodation(
                        best_accommodation, check_in_time, current_location, preferences, budget_tracker, full_itinerary)
            #        print(f"[TPC_AGENT][DEBUG] 住宿规划完成")
                    return result

        print(f"[TPC_AGENT][DEBUG] 住宿规划失败")
        return None

    def _get_nearby_accommodations(self, city, location, topk, max_distance=5.0):
        """
        获取指定位置附近的住宿列表
        
        Args:
            city (str): 城市名称
            location (str): 当前位置
            topk (int): 返回的住宿数量
            max_distance (float): 最大距离（公里）
            
        Returns:
            list: 附近的住宿列表
        """
        #print(f"[TPC_AGENT][DEBUG] 搜索附近住宿: 城市={city}, 位置={location}, 数量={topk}, 最大距离={max_distance}")
        # 使用环境API获取附近住宿数据
        env = self.day_planner.tpc_agent.env
        result = env(f"accommodations_nearby('{city}', '{location}', {topk}, {max_distance})")
        if result["success"] and hasattr(result["data"], 'iterrows'):
            accommodations = []
            for _, row in result["data"].iterrows():
                accommodation_detail = row.to_dict()
                accommodations.append(accommodation_detail)
            print(f"[TPC_AGENT][DEBUG] 搜索到 {len(accommodations)} 个附近住宿")
            return accommodations
        print(f"[TPC_AGENT][DEBUG] 附近住宿搜索失败或无结果")
        return []

    def _filter_excluded_hotels(self, accommodations_list, exclude_list):
        """
        过滤掉用户排除的酒店
        
        Args:
            accommodations_list (list): 住宿列表
            exclude_list (list): 排除的酒店名称列表
            
        Returns:
            list: 过滤后的住宿列表
        """
        print(f"[TPC_AGENT][DEBUG] 过滤排除的酒店: {exclude_list}")
        if not exclude_list:
            return accommodations_list
            
        filtered_accommodations = []
        for accommodation in accommodations_list:
            accommodation_name = accommodation.get('name', '')
            # 检查住宿名是否包含排除列表中的关键词
            excluded = False
            for exclude_name in exclude_list:
                if exclude_name in accommodation_name:
                    excluded = True
                    break
            if not excluded:
                filtered_accommodations.append(accommodation)
                
        print(f"[TPC_AGENT][DEBUG] 排除酒店后剩余 {len(filtered_accommodations)} 个住宿")
        return filtered_accommodations

    def _filter_preferred_hotels(self, accommodations_list, preferred_list):
        """
        筛选出用户偏好的酒店
        
        Args:
            accommodations_list (list): 住宿列表
            preferred_list (list): 偏好的酒店名称列表
            
        Returns:
            list: 偏好的住宿列表
        """
        print(f"[TPC_AGENT][DEBUG] 筛选偏好酒店: {preferred_list}")
        if not preferred_list:
            return []
            
        preferred_accommodations = []
        for accommodation in accommodations_list:
            accommodation_name = accommodation.get('name', '')
            # 检查住宿名是否包含偏好列表中的关键词
            for preferred_name in preferred_list:
                if preferred_name in accommodation_name:
                    preferred_accommodations.append(accommodation)
                    break
                    
        print(f"[TPC_AGENT][DEBUG] 筛选出 {len(preferred_accommodations)} 个偏好酒店")
        return preferred_accommodations

    def _filter_preferred_areas(self, accommodations_list, preferred_areas, city):
        """
        根据偏好的区域筛选住宿
        
        Args:
            accommodations_list (list): 住宿列表
            preferred_areas (list): 偏好的区域列表
            city (str): 城市名称
            
        Returns:
            list: 过滤后的住宿列表
        """
        print(f"[TPC_AGENT][DEBUG] 筛选偏好区域: {preferred_areas}")
        if not preferred_areas:
            return accommodations_list
            
        filtered_accommodations = []
        # 使用accommodations_nearby函数获取地段附近的酒店
        for area in preferred_areas:
            nearby_accommodations = self._get_nearby_accommodations(city, area, 10, 5.0)
            if nearby_accommodations:
                # 合并附近区域的酒店到结果列表中
                for accommodation in nearby_accommodations:
                    # 避免重复添加
                    if accommodation not in filtered_accommodations:
                        filtered_accommodations.append(accommodation)
        
        # 如果通过附近区域搜索没有找到酒店，则回退到更宽松的字符串匹配方式
        if not filtered_accommodations:
            print(f"[TPC_AGENT][DEBUG] 通过附近区域搜索未找到酒店，回退到宽松字符串匹配方式")
            for accommodation in accommodations_list:
                accommodation_name = accommodation.get('name', '')
                # 使用更宽松的匹配方式，检查住宿名是否包含偏好区域的关键词（忽略"的"等连接词）
                for area in preferred_areas:
                    # 移除常见的连接词以提高匹配率
                    normalized_area = area.replace('的', '').replace('附近', '')
                    normalized_name = accommodation_name.replace('的', '').replace('附近', '')
                    if normalized_area in normalized_name or normalized_name in normalized_area:
                        filtered_accommodations.append(accommodation)
                        break
        
        print(f"[TPC_AGENT][DEBUG] 区域筛选后剩余 {len(filtered_accommodations)} 个住宿")
        # 确保至少返回一个住宿，即使没有匹配的
        if not filtered_accommodations and accommodations_list:
            print(f"[TPC_AGENT][DEBUG] 未找到匹配的区域酒店，返回第一个住宿作为备选")
            filtered_accommodations.append(accommodations_list[0])
            
        return filtered_accommodations

    def _filter_hotel_type(self, accommodations_list, hotel_type):
        """
        根据酒店类型筛选住宿
        
        Args:
            accommodations_list (list): 住宿列表
            hotel_type (str): 酒店类型
            
        Returns:
            list: 过滤后的住宿列表
        """
        print(f"[TPC_AGENT][DEBUG] 筛选酒店类型: {hotel_type}")
        if not hotel_type:
            return accommodations_list
            
        filtered_accommodations = []
        for accommodation in accommodations_list:
            accommodation_type = accommodation.get('numbed', '')
            # 检查类型是否匹配，需要将两者都转换为相同类型进行比较
            if str(hotel_type) == str(accommodation_type):
                filtered_accommodations.append(accommodation)
                
        print(f"[TPC_AGENT][DEBUG] 类型筛选后剩余 {len(filtered_accommodations)} 个住宿")
        return filtered_accommodations

    def _filter_facilities(self, accommodations_list, facilities):
        """
        根据设施筛选住宿
        
        Args:
            accommodations_list (list): 住宿列表
            facilities (list): 必需设施列表
            
        Returns:
            list: 过滤后的住宿列表
        """
        print(f"[TPC_AGENT][DEBUG] 筛选设施: {facilities}")
        if not facilities:
            return accommodations_list
            
        filtered_accommodations = []
        for accommodation in accommodations_list:
            # 这里简化处理，实际可能需要更复杂的设施匹配逻辑
            # 假设设施信息存储在某个字段中
            accommodation_facilities = accommodation.get('facilities', '')
            has_all_facilities = True
            
            for facility in facilities:
                if facility not in accommodation_facilities:
                    has_all_facilities = False
                    break
                    
            if has_all_facilities:
                filtered_accommodations.append(accommodation)
                
        print(f"[TPC_AGENT][DEBUG] 设施筛选后剩余 {len(filtered_accommodations)} 个住宿")
        return filtered_accommodations

    def _filter_preferred_landmarks(self, accommodations_list, city, preferred_landmarks, max_distance):
        """
        根据偏好的地标筛选住宿
        
        Args:
            accommodations_list (list): 住宿列表
            city (str): 城市名称
            preferred_landmarks (list): 偏好的地标列表
            max_distance (float): 最大距离（公里）
            
        Returns:
            list: 过滤后的住宿列表
        """
        print(f"[TPC_AGENT][DEBUG] 筛选偏好地标: {preferred_landmarks}, 最大距离: {max_distance}")
        if not preferred_landmarks:
            return accommodations_list
            
        filtered_accommodations = []
        for accommodation in accommodations_list:
            # 检查住宿是否在偏好的地标附近
            for landmark in preferred_landmarks:
                # 这里简化处理，实际可能需要计算距离
                if landmark in accommodation.get('name', ''):
                    filtered_accommodations.append(accommodation)
                    break
                    
        print(f"[TPC_AGENT][DEBUG] 地标筛选后剩余 {len(filtered_accommodations)} 个住宿")
        return filtered_accommodations

    def _filter_by_budget(self, accommodations_list, budget):
        """
        根据预算筛选住宿
        
        Args:
            accommodations_list (list): 住宿列表
            budget (float): 住宿预算
            
        Returns:
            list: 过滤后的住宿列表
        """
        print(f"[TPC_AGENT][DEBUG] 根据预算筛选住宿: 预算={budget}")
        if budget is None:
            return accommodations_list
            
        filtered_accommodations = []
        for accommodation in accommodations_list:
            price = accommodation.get('price', 0)
            if price <= budget:
                filtered_accommodations.append(accommodation)
                
        print(f"[TPC_AGENT][DEBUG] 预算筛选后剩余 {len(filtered_accommodations)} 个住宿")
        return filtered_accommodations

    def _select_best_accommodation(self, accommodations_list, current_location):
        """
        选择最佳住宿（基于距离和偏好）
        
        选最佳住宿时，如果没有偏好，在预算够的情况下距离最短，
        如果有偏好（一般只有一个偏好，如果有多个选出都满足且距离最短的）
        
        Args:
            accommodations_list (list): 住宿列表
            current_location (str): 当前位置
            
        Returns:
            dict: 最佳住宿
        """
        print(f"[TPC_AGENT][DEBUG] 选择最佳住宿")
        # 如果没有住宿选项，返回None
        if not accommodations_list:
            print(f"[TPC_AGENT][DEBUG] 无住宿可选")
            return None
            
        # 实际实现应该考虑偏好和距离因素
        # 目前简化处理：选择第一个作为最佳住宿
        best = accommodations_list[0]
        print(f"[TPC_AGENT][DEBUG] 选中住宿: {best.get('name', '未知')}")
        return best

    def _select_best_accommodation_advanced(self, accommodations_list, city, current_location, preferences=None, full_itinerary=None):
        """
        高级住宿选择方法，根据偏好和距离选择最佳住宿
        
        Args:
            accommodations_list (list): 住宿列表
            city (str): 城市名称
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            full_itinerary (dict): 完整行程参数
            
        Returns:
            dict: 最佳住宿
        """
        print(f"[TPC_AGENT][DEBUG] 高级住宿选择: 城市={city}, 当前位置={current_location}")
        if not accommodations_list:
            print(f"[TPC_AGENT][DEBUG] 无住宿可选")
            return None
            
        # 如果用户有偏好酒店，则优先选择偏好酒店中距离最近的
        if preferences and preferences.accommodation_preferences.get('preferred_hotels'):
            print(f"[TPC_AGENT][DEBUG] 存在偏好酒店，优先选择")
            preferred_hotels = self._filter_preferred_hotels(
                accommodations_list, preferences.accommodation_preferences['preferred_hotels']
            )
            if preferred_hotels:
                # 在偏好酒店中选择距离最近的
                result = self._select_best_accommodation_by_distance(preferred_hotels, city, current_location)
                print(f"[TPC_AGENT][DEBUG] 从偏好酒店中选中: {result.get('name', '未知') if result else '无'}")
                return result
        
        # 如果有预算限制，则在距离前5的酒店中选择花费最低的
        if preferences and preferences.budget_constraint:
            total_budget = preferences.budget_constraint.get('total_budget')
            accommodation_budget = preferences.budget_constraint.get('accommodation_budget')
            
            # 如果有总预算或住宿预算限制
            if total_budget is not None or accommodation_budget is not None:
                print(f"[TPC_AGENT][DEBUG] 存在预算限制，选择性价比最高的住宿")
                # 获取距离前5的酒店
                top5_accommodations = self._get_top5_closest_accommodations(accommodations_list, city, current_location)
                if top5_accommodations:
                    # 在前5个酒店中选择花费最低的
                    result = self._select_cheapest_from_top5(top5_accommodations, preferences, full_itinerary)
                    print(f"[TPC_AGENT][DEBUG] 从性价比角度选中: {result.get('name', '未知') if result else '无'}")
                    return result
        
        # 否则选择距离最近的住宿
        result = self._select_best_accommodation_by_distance(accommodations_list, city, current_location)
        print(f"[TPC_AGENT][DEBUG] 按距离选中: {result.get('name', '未知') if result else '无'}")
        return result

    def _select_best_accommodation_by_distance(self, accommodations_list, city, current_location):
        """
        根据距离选择最近的住宿
        
        Args:
            accommodations_list (list): 住宿列表
            city (str): 城市名称
            current_location (str): 当前位置
            
        Returns:
            dict: 距离最近的住宿
        """
        print(f"[TPC_AGENT][DEBUG] 按距离选择最近住宿: 城市={city}, 当前位置={current_location}")
        if not accommodations_list:
            print(f"[TPC_AGENT][DEBUG] 无住宿可选")
            return None
            
        # 如果只有一个住宿，直接返回
        if len(accommodations_list) == 1:
            print(f"[TPC_AGENT][DEBUG] 只有一个住宿，直接选择")
            return accommodations_list[0]
            
        # 计算每个住宿到当前位置的距离
        accommodation_distances = []
        for accommodation in accommodations_list:
            accommodation_name = accommodation.get('name', '')
            distance = self._calculate_distance_by_poi(city, current_location, accommodation_name)
            accommodation_distances.append((accommodation, distance))
            
        # 按距离排序，返回最近的住宿
        accommodation_distances.sort(key=lambda x: x[1])
        best = accommodation_distances[0][0]
        print(f"[TPC_AGENT][DEBUG] 按距离选中最近住宿: {best.get('name', '未知')}, 距离: {accommodation_distances[0][1]:.2f}km")
        return best

    def _get_top5_closest_accommodations(self, accommodations_list, city, current_location):
        """
        获取距离当前位置最近的前5个住宿
        
        Args:
            accommodations_list (list): 住宿列表
            city (str): 城市名称
            current_location (str): 当前位置
            
        Returns:
            list: 距离最近的前5个住宿
        """
        print(f"[TPC_AGENT][DEBUG] 获取最近的前5个住宿: 城市={city}, 当前位置={current_location}")
        if not accommodations_list:
            print(f"[TPC_AGENT][DEBUG] 无住宿可选")
            return []
            
        # 计算每个住宿到当前位置的距离
        accommodation_distances = []
        for accommodation in accommodations_list:
            accommodation_name = accommodation.get('name', '')
            distance = self._calculate_distance_by_poi(city, current_location, accommodation_name)
            accommodation_distances.append((accommodation, distance))
            
        # 按距离排序，返回最近的前5个住宿
        accommodation_distances.sort(key=lambda x: x[1])
        top5 = accommodation_distances[:5]  # 取前5个
        print(f"[TPC_AGENT][DEBUG] 获取到 {len(top5)} 个最近住宿")
        return [item[0] for item in top5]  # 只返回住宿对象列表

    def _select_cheapest_from_top5(self, top5_accommodations, preferences, full_itinerary=None):
        """
        在前5个最近的酒店中选择花费最低的
        
        Args:
            top5_accommodations (list): 前5个最近的住宿列表
            preferences (UserPreferences): 用户偏好设置
            full_itinerary (dict): 完整行程参数
            
        Returns:
            dict: 花费最低的住宿
        """
        print(f"[TPC_AGENT][DEBUG] 从最近的5个住宿中选择最便宜的")
        if not top5_accommodations:
            print(f"[TPC_AGENT][DEBUG] 无住宿可选")
            return None
            
        min_cost_accommodation = None
        min_cost = float('inf')
        
        # 获取人数信息
        people_number = 1
        if full_itinerary:
            people_number = full_itinerary.get('people_number', 1)
        print(f"[TPC_AGENT][DEBUG] 入住人数: {people_number}")
        
        # 遍历前5个酒店，计算每个酒店的花费
        for accommodation in top5_accommodations:
            # 获取房间单价
            price_per_room = accommodation.get('price', 0)
            # 获取床数
            numbed = accommodation.get('numbed', 1)
            
            # 计算需要的房间数（向上取整）
            import math
            rooms_needed = math.ceil(people_number / numbed)
            
            # 计算总花费
            total_cost = price_per_room * rooms_needed
            
            print(f"[TPC_AGENT][DEBUG] 住宿 {accommodation.get('name', '未知')}: 单价={price_per_room}, 床数={numbed}, 需要房间数={rooms_needed}, 总花费={total_cost}")
            
            # 选择花费最低的
            if total_cost < min_cost:
                min_cost = total_cost
                min_cost_accommodation = accommodation
                
        if min_cost_accommodation:
            print(f"[TPC_AGENT][DEBUG] 选中最便宜住宿: {min_cost_accommodation.get('name', '未知')}, 花费: {min_cost}")
        else:
            print(f"[TPC_AGENT][DEBUG] 未找到合适的住宿")
        return min_cost_accommodation

    def _calculate_distance_by_poi(self, city, location1_name, location2_name):
        """
        通过POI搜索获取两个地点的坐标并计算距离
        
        Args:
            city (str): 城市名称
            location1_name (str): 位置1的名称
            location2_name (str): 位置2的名称
            
        Returns:
            float: 两点之间的距离（公里）
        """
        #print(f"[TPC_AGENT][DEBUG] 计算两点距离: 城市={city}, 位置1={location1_name}, 位置2={location2_name}")
        try:
            from ...environment.tools import Poi
            poi = Poi()
            
            # 获取两个地点的坐标
            coord1 = poi.search(city, location1_name)
            coord2 = poi.search(city, location2_name)
            
            if coord1 and coord2:
                # 计算距离（使用经纬度计算）
                # 注意：poi.search返回的是一个元组(lat, lon)，而不是字典
                distance = self._haversine_distance(
                    coord1[0], coord1[1], 
                    coord2[0], coord2[1]
                )
                #print(f"[TPC_AGENT][DEBUG] 距离计算结果: {distance:.2f}km")
                return distance
        except Exception as e:
            print(f"[TPC_AGENT][DEBUG] 计算距离时出错: {e}")
            pass
        
        # 如果无法计算，返回默认值
        print(f"[TPC_AGENT][DEBUG] 距离计算失败，返回默认值 1.0km")
        return 1.0

    def _haversine_distance(self, lat1, lon1, lat2, lon2):
        """
        使用 Haversine 公式计算两个经纬度点之间的距离
        
        Args:
            lat1 (float): 第一个点的纬度
            lon1 (float): 第一个点的经度
            lat2 (float): 第二个点的纬度
            lon2 (float): 第二个点的经度
            
        Returns:
            float: 两点之间的距离（公里）
        """
        import math
        
        # 地球半径（公里）
        R = 6371.0
        
        # 转换为弧度
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # 计算差值
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        # Haversine 公式
        a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        # 计算距离
        distance = R * c
        return distance

    def _get_accommodation_details(self, city, accommodation_id):
        """
        获取住宿详细信息
        
        Args:
            city (str): 城市名称
            accommodation_id (int): 住宿ID
            
        Returns:
            dict: 住宿详细信息
        """
        #print(f"[TPC_AGENT][DEBUG] 获取住宿详细信息: 城市={city}, ID={accommodation_id}")
        env = self.day_planner.tpc_agent.env
        result = env(f"accommodations_select('{city}', 'id', lambda x: x == {accommodation_id})")
        
        if result["success"] and len(result["data"]) > 0:
            details = result["data"].iloc[0].to_dict()
            #print(f"[TPC_AGENT][DEBUG] 获取到住宿详细信息: {details.get('name', '未知')}")
            return details
        print(f"[TPC_AGENT][DEBUG] 未获取到住宿详细信息")
        return None

    def _get_city_accommodations(self, city):
        """
        获取指定城市的所有住宿列表
        
        Args:
            city (str): 城市名称
            
        Returns:
            list: 城市住宿列表
        """
        ##print(f"[TPC_AGENT][DEBUG] 获取城市所有住宿: 城市={city}")
        # 使用环境API获取住宿数据
        env = self.day_planner.tpc_agent.env
        result = env(f"accommodations_keys('{city}')")
        
        if result["success"]:
            # 获取住宿详细信息
            accommodations = []
            for accommodation_key, accommodation_type in result["data"]:
                # 获取具体住宿信息
                detail_result = env(f"accommodations_select('{city}', 'name', lambda x: x == '{accommodation_key}')")
                if detail_result["success"] and len(detail_result["data"]) > 0:
                    accommodation_detail = detail_result["data"].iloc[0].to_dict()
                    accommodation_detail['type'] = accommodation_type
                    accommodations.append(accommodation_detail)
         #   print(f"[TPC_AGENT][DEBUG] 获取到 {len(accommodations)} 个住宿")
            return accommodations
        #print(f"[TPC_AGENT][DEBUG] 获取城市住宿失败")
        return []

    def _plan_single_accommodation(self, accommodation, check_in_time, current_location, 
                                 preferences, budget_tracker, full_itinerary):
        """
        规划单个住宿活动，包括时间、交通等信息，按照output_schema格式组织结果
        
        Args:
            accommodation (dict): 住宿信息
            check_in_time (str): 入住时间
            current_location (str): 当前位置
            preferences (UserPreferences): 用户偏好设置
            budget_tracker (BudgetTracker): 预算跟踪器
            full_itinerary (dict): 完整行程参数
            
        Returns:
            dict: 规划好的住宿活动详情，符合output_schema格式
        """
       # print(f"[TPC_AGENT][DEBUG] 开始规划单个住宿: {accommodation.get('name')}")
        # 获取住宿名称和目标城市
        accommodation_name = accommodation.get('name', '')
        target_city = full_itinerary.get('target_city', '')
        
        # 规划从当前位置到住宿的交通方式
        transport_info = []
        if current_location != accommodation_name:
            print(f"[TPC_AGENT][DEBUG] 规划从 {current_location} 到 {accommodation_name} 的交通")
            # 使用市内交通规划器计算交通方式
            best_transport = self.city_transport_planner.plan_transport(
                self.day_planner.tpc_agent.env,
                target_city,
                current_location,
                accommodation_name,
                check_in_time,
                preferences
            )
            
            # 如果成功计算出交通方式，则添加到交通信息中
            if best_transport:
                #print(f"[TPC_AGENT][DEBUG] 规划到住宿的交通成功: {best_transport}")
                # 检查是否有完整的交通链信息（如地铁的步行+地铁+步行）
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
                
                # 入住开始时间是交通的结束时间
                check_in_time = best_transport['end_time']
               # print(f"[TPC_AGENT][DEBUG] 更新入住时间为交通结束时间: {check_in_time}")
        
        # 设置退房时间为23:59
        end_time = "23:59"
       # print(f"[TPC_AGENT][DEBUG] 设置退房时间为: {end_time}")
        
        # 获取人数信息
        people_number = full_itinerary.get('people_number', 1)
        # 获取房间床数
        numbed = accommodation.get('numbed', 1)
        # 计算需要的房间数，向上取整
        import math
        rooms_needed = math.ceil(people_number / numbed)
       # print(f"[TPC_AGENT][DEBUG] 入住人数: {people_number}, 房间床数: {numbed}, 需要房间数: {rooms_needed}")
        
        # 创建活动对象，符合output_schema格式
        activity = {
            "type": "accommodation",
            "start_time": check_in_time,
            "end_time": end_time,
            "price": accommodation.get('price', 0),
            "room_type": numbed,  # room_type字段来自房间数据的numbed字段
            "rooms": rooms_needed,  # tickets字段表示预订的房间数
            "cost": accommodation.get('price', 0) * rooms_needed,  # cost = price * rooms
            "position": accommodation_name,
            "transports": transport_info
        }
        #print(f"[TPC_AGENT][DEBUG] 住宿活动信息: {activity}")
        
        # 如果有预算跟踪器，更新预算（包含交通费用）
        if budget_tracker:
            activity_cost = accommodation.get('price', 0) * rooms_needed
            # 加上交通费用
            transport_cost = sum(t['cost'] for t in transport_info)
            total_cost = activity_cost + transport_cost
           # print(f"[TPC_AGENT][DEBUG] 住宿费用: {activity_cost}, 交通费用: {transport_cost}, 总费用: {total_cost}")
            budget_tracker.update_budget(total_cost)
        
        #print(f"[TPC_AGENT][DEBUG] 单个住宿规划完成")
        return activity