class ConstraintChecker:
    """
    约束检查器
    负责检查各种行程约束条件，包括时间、预算、类型等约束
    """

    def __init__(self, tpc_agent):
        """
        初始化约束检查器
        
        Args:
            tpc_agent (TPCAgent): TPC Agent实例
        """
        self.tpc_agent = tpc_agent

    def check_constraints(self, activity, preferences, current_time, budget_tracker=None):
        """
        检查活动是否满足各种约束条件
        
        Args:
            activity (dict): 活动信息
            preferences (UserPreferences): 用户偏好设置
            current_time (str): 当前时间
            budget_tracker (BudgetTracker): 预算跟踪器
            
        Returns:
            bool: 是否满足约束条件
        """
        # 时间窗约束检查
        if not self._check_time_constraints(activity, preferences, current_time):
            return False
            
        # 预算约束检查
        if budget_tracker and not self._check_budget_constraints(activity, budget_tracker):
            return False
            
        # 类型约束检查
        if not self._check_type_constraints(activity, preferences):
            return False
            
        return True

    def calculate_priority_score(self, activity, preferences, distance_rank=None):
        """
        计算活动的优先级分数
        
        Args:
            activity (dict): 活动信息
            preferences (UserPreferences): 用户偏好设置
            distance_rank (int): 距离排名（越小越近），用于计算距离权重
            
        Returns:
            int: 优先级分数
        """
        score = 0
        activity_name = activity.get('name', '')
        activity_type = activity.get('type', '')
        
        # 必去景点最高优先级 (999分)
        must_visit = preferences.attraction_constraints.get('must_visit', [])
        if activity_name in must_visit:
            return 999
            
        # 偏好类型景点 (100分)
        preferred_types = preferences.attraction_constraints.get('preferred_types', [])
        if activity_type in preferred_types:
            score += 100
            
        # 距离权重：根据距离排名计算权重，最近的给予较高权重，但不超过用户偏好权重
        # 距离排名越小表示越近，权重越高，但最大不超过50分
        if distance_rank is not None:
            # 计算距离权重：前20名内线性递减，第一名+50分，第二名+47分，...，第20名+0分
            # 第40名内线性递减，第21名+10分，第40名+0分
            if distance_rank <= 20:
                distance_score = max(0, 50 - (distance_rank - 1) * 50 // 19)  # 50到0的线性递减
                score += distance_score
            elif distance_rank <= 40:
                distance_score = max(0, 20 - (distance_rank - 20) * 20 // 20)  # 20到0的线性递减
                score += distance_score
            
        return score

    def _check_time_constraints(self, activity, preferences, current_time):
        """
        检查时间约束
        
        Args:
            activity (dict): 活动信息
            preferences (UserPreferences): 用户偏好设置
            current_time (str): 当前时间
            
        Returns:
            bool: 是否满足时间约束
        """
        activity_name = activity.get('name', '')
        activity_type = activity.get('type', '')
        
        # 检查景点到达时间约束
        arrival_constraints = preferences.time_preferences.get('attraction_arrival_constraints', {})
        # 确保arrival_constraints是字典类型
        if isinstance(arrival_constraints, dict) and activity_type == 'attraction' and activity_name in arrival_constraints:
            required_time = arrival_constraints[activity_name]
            if current_time > required_time:
                return False
                
        # 检查景点离开时间约束
        departure_constraints = preferences.time_preferences.get('attraction_departure_constraints', {})
        # 确保departure_constraints是字典类型
        if isinstance(departure_constraints, dict) and activity_type == 'attraction' and activity_name in departure_constraints:
            required_time = departure_constraints[activity_name]
            # 这里需要根据活动持续时间计算离开时间
            # 简化处理，假设活动持续2小时
            from .tools.time import TimeTools
            time_tools = TimeTools()
            departure_time = time_tools.add_time(current_time, 2.0)  # 增加2小时
            if departure_time < required_time:
                return False
                
        # # 检查景点结束时间是否超过限制时间
        # if activity_type == 'attraction':
        #     end_time = activity.get('end_time', '')
        #     # 检查上午景点是否在13:00之前结束
        #     if end_time > '13:00':
        #         print(f"[TPC_AGENT][DEBUG] 景点结束时间 {end_time} 超过上午限制时间13:00")
        #         return False
        #     # 检查下午景点是否在19:00之前结束
        #     if end_time > '19:00':
        #         print(f"[TPC_AGENT][DEBUG] 景点结束时间 {end_time} 超过下午限制时间19:00")
        #         return False
                
        return True

    def _check_budget_constraints(self, activity, budget_tracker):
        """
        检查预算约束
        
        Args:
            activity (dict): 活动信息
            budget_tracker (BudgetTracker): 预算跟踪器
            
        Returns:
            bool: 是否满足预算约束
        """
        activity_cost = activity.get('cost', 0)
        return budget_tracker.check_budget_availability(activity_cost)

    def _check_type_constraints(self, activity, preferences):
        """
        检查类型约束
        
        Args:
            activity (dict): 活动信息
            preferences (UserPreferences): 用户偏好设置
            
        Returns:
            bool: 是否满足类型约束
        """
        activity_type = activity.get('type', '')
        
        # 检查排除的类型
        exclude_types = preferences.attraction_constraints.get('exclude_types', [])
        if activity_type in exclude_types:
            return False
            
        return True