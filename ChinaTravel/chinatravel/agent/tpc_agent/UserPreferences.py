class UserPreferences:
    """用户个性化偏好配置"""

    def __init__(self):
        # ===== 景点偏好 =====
        self.attraction_constraints = {
            'must_visit': [],  # 必去景点列表 ['宽窄巷子', '武侯祠']
            'exclude': [],  # 排除景点列表 ['某景区']
            'free_only': False,  # 只去免费景点
            'preferred_types': [],
            #偏好类型 ['人文景观', '文化旅游区', '自然风光', '历史古迹', '商业街区', '公园', '博物馆 / 纪念馆',
            #'美术馆 / 艺术馆', '大学校园', '游乐园 / 体育娱乐', '红色景点', '磁浮列车']
            'exclude_types': []  # 排除类型 ['人文景观', '文化旅游区', '自然风光', '历史古迹', '商业街区', '公园', '博物馆/纪念馆', '美术馆/艺术馆', '大学校园', '游乐园/体育娱乐', '红色景点', '磁浮列车']
        }

        # ===== 餐饮偏好 =====
        self.dining_preferences = {
            'cuisines': [],
            # 想吃的菜系 [西藏菜，东北菜，云南菜，其他，江浙菜，其他中餐，创意菜，日本料理，小吃，酒吧/酒馆，闽菜，川菜，新疆菜 ，烧烤，本帮菜，东南亚菜，西餐，海鲜，火锅，韩国料理，清真菜，北京菜，湖北菜，徽菜，农家菜，素食，快餐简餐，自助餐，茶馆/茶室，面包甜点，粤菜，咖啡店，湘菜，海鲜，亚洲菜，鲁菜，拉美料理，台湾菜，中东料理，西北菜，中餐]
            'exclude_cuisines': [],
            # 不吃的菜系 [西藏菜，东北菜，云南菜，其他，江浙菜，其他中餐，创意菜，日本料理，小吃，酒吧/酒馆，闽菜，川菜，新疆菜 ，烧烤，本帮菜，东南亚菜，西餐，海鲜，火锅，韩国料理，清真菜，北京菜，湖北菜，徽菜，农家菜，素食，快餐简餐，自助餐，茶馆/茶室，面包甜点，粤菜，咖啡店，湘菜，海鲜，亚洲菜，鲁菜，拉美料理，台湾菜，中东料理，西北菜，中餐]
            'must_try': [],  # 必吃餐厅 []
            'dietary_restrictions': [],  # 饮食限制 ['素食', '清真'']
            'local_cuisine_priority': True  # 是否优先本地特色
        }

        # ===== 住宿偏好 =====
        self.accommodation_preferences = {
            'preferred_areas': [],  # 偏好区域 ['春熙路', '宽窄巷子']
            'facilities': [],
            # 必需设施 [停车场，免费停车，桑拿，多功能厅，泳池，机器人服务，窗外好景，Boss推荐，儿童乐园，充电桩，管家服务，SPA，智能马桶，棋牌室，洗衣房，空调，私人泳池，智能客控，24小时前台，别墅，动人夜景，历史名宅，园林建筑，提前入园，行政酒廊，钓鱼，日光浴场，网红泳池]
            'hotel_type': None,  # 酒店类型 ('单床房，双床房，山景房，江河景房，家庭房，影音房，情侣房，电竞房，湖景房，民宿'，公寓)

            'preferred_hotels': [],  # 偏好酒店列表
            'exclude_hotels': [],  # 排除酒店列表

            'location_radius': {},  # 位置半径约束
            'preferred_landmarks': [],  # 偏好地标周边
            'max_distance_to_landmark': None,  # 距离地标最远距离(km)
        }

        # ===== 交通偏好 =====
        self.transport_preferences = {
            'to_destination_avoid_modes': [],  # 前往目的地避免交通工具 ['airplane', 'train']
            'return_avoid_modes': [],  # 返回交通避免工具 ['airplane', 'train']
            'to_destination_prefer_modes': [],  # 前往目的地偏好交通工具 ['airplane', 'train']
            'return_prefer_modes': [],  # 返回交通偏好工具 ['airplane', 'train']
            'city_avoid_modes': [],  # 城市避免的交通方式['car', 'walk’,’metro’ ']
            'city_prefer_modes': [],  # 城市偏好的交通方式['car', 'walk’,’metro’]
        }

        # ===== 时间偏好 =====
        self.time_preferences = {
            # 景点时间偏好
            'attraction_duration_ranges': {},  # 景点停留时间要求 {'景点名': (min_minutes, max_minutes)}
            'attraction_arrival_constraints': {},  # 景点到达时间约束 {'景点名': '不晚于HH:MM'}
            'attraction_departure_constraints': {},  # 景点离开时间约束 {'景点名': '不早于HH:MM'}
            'attraction_visit_time_windows': {},  # 景点游览时间段偏好 {'景点名': ('开始时间', '结束时间')},
            
            # 餐厅时间偏好
            'restaurant_duration_ranges': {},  # 餐厅用餐时间要求 {'餐厅名': (min_minutes, max_minutes)}
            'restaurant_arrival_constraints': {},  # 餐厅到达时间约束 {'餐厅名': '不晚于HH:MM'}
            'restaurant_departure_constraints': {},  # 餐厅离开时间约束 {'餐厅名': '不早于HH:MM'}
            'restaurant_visit_time_windows': {},  # 餐厅用餐时间段偏好 {'餐厅名': ('开始时间', '结束时间')},
            
            # 酒店时间偏好
            'hotel_duration_ranges': {},  # 酒店住宿时间要求 {'酒店名': (min_hours, max_hours)}
            'hotel_check_in_constraints': {},  # 酒店入住时间约束 {'酒店名': '不早于HH:MM'}
            'hotel_check_out_constraints': {},  # 酒店退房时间约束 {'酒店名': '不晚于HH:MM'}
            'hotel_visit_time_windows': {},  # 酒店可入住时间段偏好 {'酒店名': ('开始时间', '结束时间')},
            
            # 日常时间偏好
            'daily_time_windows': {  # 每日固定时间段偏好
                'morning': ('08:00', '12:00'),  # 上午时间段
                'afternoon': ('14:00', '18:00'),  # 下午时间段
                'evening': ('19:00', '22:00')  # 晚上时间段
            },
            'preferred_visit_periods': [],  # 偏好游览时段 ['morning', 'afternoon', 'evening']
            'hotel_check_in': ('14:00', '16:00'),  # 偏好入住时间段
            'hotel_check_out': ('10:00', '12:00'),  # 偏好退房时间段
        }

        # ===== 预算约束 =====
        self.budget_constraint = {
            'total_budget': None,  # 总预算 (元)
            'accommodation_budget': None,  # 住宿预算
            'food_budget': None,  # 餐饮预算
            'attraction_budget': None,  # 游览预算
            'cross_city_transport_budget': None,  # 跨城市交通预算
            'city_transport_budget': None  # 城市内出行预算
        }

        # ===== 其他偏好 =====
        self.other_preferences = {
            'accessibility_required': False,  # 若两地点间交通距离超过x千米，则打车出行
        }

    def update_preferences(self, preference_dict):
        """
        更新用户偏好设置
        :param preference_dict: 包含偏好设置的字典
        """
        for category, preferences in preference_dict.items():
            if hasattr(self, category):
                category_dict = getattr(self, category)
                if isinstance(category_dict, dict) and isinstance(preferences, dict):
                    for key, value in preferences.items():
                        category_dict[key] = value

    def clean_preference_values(self):
        """
        清洗所有偏好值中的"的"字符，去除"的"及其前面的内容
        例如："新街口附近的烤肉店" -> "烤肉店"
        """
        # 清洗景点偏好
        if 'must_visit' in self.attraction_constraints:
            self.attraction_constraints['must_visit'] = [
                self._clean_value(item) for item in self.attraction_constraints['must_visit']
            ]
        if 'exclude' in self.attraction_constraints:
            self.attraction_constraints['exclude'] = [
                self._clean_value(item) for item in self.attraction_constraints['exclude']
            ]

        # 清洗餐饮偏好
        if 'cuisines' in self.dining_preferences:
            self.dining_preferences['cuisines'] = [
                self._clean_value(item) for item in self.dining_preferences['cuisines']
            ]
        if 'exclude_cuisines' in self.dining_preferences:
            self.dining_preferences['exclude_cuisines'] = [
                self._clean_value(item) for item in self.dining_preferences['exclude_cuisines']
            ]
        if 'must_try' in self.dining_preferences:
            self.dining_preferences['must_try'] = [
                self._clean_value(item) for item in self.dining_preferences['must_try']
            ]

        # 清洗住宿偏好
        if 'preferred_areas' in self.accommodation_preferences:
            self.accommodation_preferences['preferred_areas'] = [
                self._clean_value(item) for item in self.accommodation_preferences['preferred_areas']
            ]
        if 'preferred_hotels' in self.accommodation_preferences:
            self.accommodation_preferences['preferred_hotels'] = [
                self._process_hotel_name(item) for item in self.accommodation_preferences['preferred_hotels']
            ]
        if 'exclude_hotels' in self.accommodation_preferences:
            self.accommodation_preferences['exclude_hotels'] = [
                self._process_hotel_name(item) for item in self.accommodation_preferences['exclude_hotels']
            ]
        if 'preferred_landmarks' in self.accommodation_preferences:
            self.accommodation_preferences['preferred_landmarks'] = [
                self._clean_value(item) for item in self.accommodation_preferences['preferred_landmarks']
            ]
            
        # 对hotel_type进行映射处理
        if 'hotel_type' in self.accommodation_preferences and self.accommodation_preferences['hotel_type']:
            hotel_type = self.accommodation_preferences['hotel_type']
            # 单床房、大床房映射为1
            if hotel_type in ['单床房', '大床房','情侣房']:
                self.accommodation_preferences['hotel_type'] = 1
            # 双床房、标间、情侣房映射为2
            elif hotel_type in ['双床房', '标间']:
                self.accommodation_preferences['hotel_type'] = 2

    def _clean_value(self, value):
        """
        清洗单个偏好值中的"的"字符，去除"的"及其前面的内容
        例如："新街口附近的烤肉店" -> "烤肉店"
        
        Args:
            value (str or list): 需要清洗的偏好值
            
        Returns:
            str or list: 清洗后的偏好值
        """
        if isinstance(value, str):
            if '的' in value:
                # 找到最后一个"的"字符的位置
                last_index = value.rfind('的')
                # 只保留"的"字符后面的部分
                return value[last_index + 1:]
            return value
        elif isinstance(value, list):
            # 如果是列表，对每个元素进行清洗
            return [self._clean_value(item) for item in value]
        else:
            return value

    def _process_hotel_name(self, value):
        """
        处理酒店名称，如果有xxx的xxx，把前面的xxx换到后面变成（xxx店）
        例如：新街口的烤肉店，变成烤肉店（新街口店）
        
        Args:
            value (str or list): 需要处理的酒店名称
            
        Returns:
            str or list: 处理后的酒店名称
        """
        if isinstance(value, str):
            if '的' in value:
                # 找到最后一个"的"字符的位置
                last_index = value.rfind('的')
                # 提取"的"前面的部分作为地点
                location = value[:last_index]
                # 提取"的"后面的部分作为名称
                name = value[last_index + 1:]
                # 组合成新格式：名称（地点店）
                return f"{name}（{location}店）"
            return value
        elif isinstance(value, list):
            # 如果是列表，对每个元素进行处理
            return [self._process_hotel_name(item) for item in value]
        else:
            return value
