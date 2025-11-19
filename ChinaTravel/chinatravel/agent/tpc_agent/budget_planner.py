class BudgetPlanner:
    """
    预算规划器
    负责管理旅行过程中的各项预算，包括总预算和各类别的预算分配
    """

    def __init__(self, user_preferences=None, people_number=1):
        """
        初始化预算规划器
        
        Args:
            user_preferences (UserPreferences): 用户偏好设置，包含预算信息
            people_number (int): 旅行人数
        """
        self.people_number = people_number
        
        # 初始化各项预算
        self.total_budget = None
        self.accommodation_budget = None
        self.food_budget = None
        self.attraction_budget = None
        self.cross_city_transport_budget = None
        self.city_transport_budget = None
        
        # 初始化已使用预算
        self.used_total_budget = 0.0
        self.used_accommodation_budget = 0.0
        self.used_food_budget = 0.0
        self.used_attraction_budget = 0.0
        self.used_cross_city_transport_budget = 0.0
        self.used_city_transport_budget = 0.0
        
        # 如果提供了用户偏好设置，则从中提取预算信息
        if user_preferences:
            self._extract_budget_from_preferences(user_preferences)
    
    def _extract_budget_from_preferences(self, user_preferences):
        """
        从用户偏好设置中提取预算信息
        
        Args:
            user_preferences (UserPreferences): 用户偏好设置
        """
        budget_constraints = user_preferences.budget_constraint
        
        # 提取各项预算（考虑人数）
        self.total_budget = self._calculate_total_budget(
            budget_constraints.get('total_budget'))
        self.accommodation_budget = self._calculate_total_budget(
            budget_constraints.get('accommodation_budget'))
        self.food_budget = self._calculate_total_budget(
            budget_constraints.get('food_budget'))
        self.attraction_budget = self._calculate_total_budget(
            budget_constraints.get('attraction_budget'))
        self.cross_city_transport_budget = self._calculate_total_budget(
            budget_constraints.get('cross_city_transport_budget'))
        self.city_transport_budget = self._calculate_total_budget(
            budget_constraints.get('city_transport_budget'))
    
    def _calculate_total_budget(self, budget):
        """
        计算考虑人数的总预算
        
        Args:
            budget (float): 单人预算
            
        Returns:
            float: 考虑人数的总预算
        """
        if budget is None:
            return None
        # 确保people_number不为None，如果为None则默认为1
        people_number = self.people_number if self.people_number is not None else 1
        return float(budget) * people_number
    
    def update_budget(self, cost, category=None):
        """
        更新预算使用情况
        
        Args:
            cost (float): 花费金额
            category (str): 预算类别 ('accommodation', 'food', 'attraction', 
                          'cross_city_transport', 'city_transport')
        """
        # 更新总预算
        self.used_total_budget += cost
        
        # 根据类别更新相应预算
        if category == 'accommodation':
            self.used_accommodation_budget += cost
        elif category == 'food':
            self.used_food_budget += cost
        elif category == 'attraction':
            self.used_attraction_budget += cost
        elif category == 'cross_city_transport':
            self.used_cross_city_transport_budget += cost
        elif category == 'city_transport':
            self.used_city_transport_budget += cost
    
    def check_budget_availability(self, cost, category=None):
        """
        检查预算是否足够
        
        Args:
            cost (float): 需要检查的花费金额
            category (str): 预算类别
            
        Returns:
            bool: 预算是否足够
        """
        # 检查总预算
        if self.total_budget is not None:
            if self.used_total_budget + cost > float(self.total_budget):
                return False
        
        # 根据类别检查相应预算
        if category == 'accommodation' and self.accommodation_budget is not None:
            if self.used_accommodation_budget + cost > float(self.accommodation_budget):
                return False
        elif category == 'food' and self.food_budget is not None:
            if self.used_food_budget + cost > float(self.food_budget):
                return False
        elif category == 'attraction' and self.attraction_budget is not None:
            if self.used_attraction_budget + cost > float(self.attraction_budget):
                return False
        elif category == 'cross_city_transport' and self.cross_city_transport_budget is not None:
            if self.used_cross_city_transport_budget + cost > float(self.cross_city_transport_budget):
                return False
        elif category == 'city_transport' and self.city_transport_budget is not None:
            if self.used_city_transport_budget + cost > float(self.city_transport_budget):
                return False
                
        return True
    
    def get_remaining_budget(self, category=None):
        """
        获取剩余预算
        
        Args:
            category (str): 预算类别
            
        Returns:
            float: 剩余预算金额
        """
        if category == 'accommodation':
            if self.accommodation_budget is not None:
                return float(self.accommodation_budget) - self.used_accommodation_budget
            else:
                # 如果没有特定预算，则返回总预算的剩余部分
                return self.get_remaining_total_budget()
        elif category == 'food':
            if self.food_budget is not None:
                return float(self.food_budget) - self.used_food_budget
            else:
                return self.get_remaining_total_budget()
        elif category == 'attraction':
            if self.attraction_budget is not None:
                return float(self.attraction_budget) - self.used_attraction_budget
            else:
                return self.get_remaining_total_budget()
        elif category == 'cross_city_transport':
            if self.cross_city_transport_budget is not None:
                return float(self.cross_city_transport_budget) - self.used_cross_city_transport_budget
            else:
                return self.get_remaining_total_budget()
        elif category == 'city_transport':
            if self.city_transport_budget is not None:
                return float(self.city_transport_budget) - self.used_city_transport_budget
            else:
                return self.get_remaining_total_budget()
        else:
            return self.get_remaining_total_budget()
    
    def get_remaining_total_budget(self):
        """
        获取总剩余预算
        
        Returns:
            float: 总剩余预算金额
        """
        if self.total_budget is not None:
            return float(self.total_budget) - self.used_total_budget
        return float('inf')  # 如果没有设置总预算，返回无穷大
    
    def get_budget_summary(self):
        """
        获取预算使用情况摘要
        
        Returns:
            dict: 包含各项预算使用情况的字典
        """
        return {
            'total': {
                'allocated': self.total_budget,
                'used': self.used_total_budget,
                'remaining': self.get_remaining_total_budget()
            },
            'accommodation': {
                'allocated': self.accommodation_budget,
                'used': self.used_accommodation_budget,
                'remaining': self.get_remaining_budget('accommodation')
            },
            'food': {
                'allocated': self.food_budget,
                'used': self.used_food_budget,
                'remaining': self.get_remaining_budget('food')
            },
            'attraction': {
                'allocated': self.attraction_budget,
                'used': self.used_attraction_budget,
                'remaining': self.get_remaining_budget('attraction')
            },
            'cross_city_transport': {
                'allocated': self.cross_city_transport_budget,
                'used': self.used_cross_city_transport_budget,
                'remaining': self.get_remaining_budget('cross_city_transport')
            },
            'city_transport': {
                'allocated': self.city_transport_budget,
                'used': self.used_city_transport_budget,
                'remaining': self.get_remaining_budget('city_transport')
            }
        }