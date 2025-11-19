class BudgetTracker:
    """预算追踪和控制"""

    def __init__(self, total_budget, daily_budget=None):
        self.total_budget = total_budget
        self.daily_budget = daily_budget

        # 已花费统计
        self.spent = {
            'transport': 0,
            'accommodation': 0,
            'food': 0,
            'attraction': 0,
            'other': 0
        }

        # 每日花费
        self.daily_spent = {}

    def can_afford(self, category, amount, day=None):
        """检查是否能承担某项花费"""
        # 检查总预算
        total_spent = sum(self.spent.values())
        if total_spent + amount > self.total_budget:
            return False

        # 检查每日预算
        if self.daily_budget and day:
            day_spent = self.daily_spent.get(day, 0)
            if day_spent + amount > self.daily_budget:
                return False

        return True

    def add_expense(self, category, amount, day=None):
        """添加花费记录"""
        self.spent[category] += amount
        if day:
            self.daily_spent[day] = self.daily_spent.get(day, 0) + amount

    def get_remaining_budget(self, category=None):
        """获取剩余预算"""
        total_spent = sum(self.spent.values())
        remaining = self.total_budget - total_spent
        return remaining

    def get_category_limit(self, category):
        """获取某类别的预算上限"""
        # 根据预算分配策略计算
        allocations = {
            'transport': 0.3,
            'accommodation': 0.35,
            'food': 0.25,
            'attraction': 0.1
        }
        return self.total_budget * allocations.get(category, 0)
