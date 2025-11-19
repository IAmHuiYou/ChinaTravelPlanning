import json
from .UserPreferences import UserPreferences


class TransportSelector:
    """
    跨城交通选择器
    根据用户基本信息和偏好参数选择最佳的跨城交通方式
    """
    
    def __init__(self):
        """
        初始化TransportSelector
        """
        pass
    
    def select_best_transport(self, env, full_itinerary, user_preferences, direction='outbound', full_itinerary_param=None):
        """
        选择最佳跨城交通
        
        Args:
            env: 环境对象，用于获取交通信息
            full_itinerary (dict): 包含用户基本信息和行程规划的完整参数
            user_preferences (UserPreferences): 用户偏好设置
            direction (str): 交通方向，'outbound'表示去程，'return'表示返程
            full_itinerary_param (dict): 完整行程规划参数，用于存储规划结果
            
        Returns:
            dict: 最佳交通选择
        """
        # 获取跨城交通信息
        start_city = full_itinerary['start_city']
        target_city = full_itinerary['target_city']
        people_number = full_itinerary['people_number']
        
        # 根据方向确定起止城市
        if direction == 'outbound':
            from_city, to_city = start_city, target_city
        else:  # return
            from_city, to_city = target_city, start_city
        
        # 获取所有可能的交通方式
        transport_options = []
        
        # 获取火车信息
        train_command = f"intercity_transport_select('{from_city}', '{to_city}', 'train')"
        #print(f"[TPC_AGENT][DEBUG] 调用env函数的参数: {train_command}")
        train_result = env(train_command)
        
        if train_result["success"]:
            train_data = train_result["whole_data"]
            if len(train_data) > 0:
                for _, row in train_data.iterrows():
                    # 计算所有人的总费用
                    total_cost = float(row['Cost']) * people_number
                    option = {
                        'type': 'train',
                        'start': from_city,
                        'end': to_city,
                        'TrainID': row['TrainID'],
                        'BeginTime': row['BeginTime'],
                        'ArrivalTime': row['EndTime'],
                        'cost': total_cost,
                        'tickets': people_number,
                        'price': float(row['Cost']),
                        'Duration': self._calculate_duration(row['BeginTime'], row['EndTime']),
                        'PerPersonCost': float(row['Cost']),
                        'From': row['From'] if 'From' in row else from_city,
                        'To': row['To'] if 'To' in row else to_city,
                        'transports': [],
                        'position':row['From']
                    }
                    transport_options.append(option)
        
        # 获取飞机信息
        airplane_command = f"intercity_transport_select('{from_city}', '{to_city}', 'airplane')"
        #print(f"[TPC_AGENT][DEBUG] 调用env函数的参数: {airplane_command}")
        airplane_result = env(airplane_command)
        
        if airplane_result["success"]:
            airplane_data = airplane_result["whole_data"]
            if len(airplane_data) > 0:
                for _, row in airplane_data.iterrows():
                    # 计算所有人的总费用
                    total_cost = float(row['Cost']) * people_number
                    option = {
                        'type': 'airplane',
                        'start': from_city,
                        'end': to_city,
                        'FlightID': row['FlightID'],
                        'BeginTime': row['BeginTime'],
                        'ArrivalTime': row['EndTime'],
                        'cost': total_cost,
                        'price': float(row['Cost']),
                        'tickets': people_number,
                        'Duration': self._calculate_duration(row['BeginTime'], row['EndTime']),
                        'PerPersonCost': float(row['Cost']),
                        'From': row['From'] if 'From' in row else from_city,
                        'To': row['To'] if 'To' in row else to_city,
                        'position':row['From'] ,
                        'transports': []
                    }
                    transport_options.append(option)
        
        # 根据用户偏好过滤交通选项
        filtered_options = self._filter_by_preferences(transport_options, user_preferences, direction)
        
        # 根据预算约束进一步过滤
        budget_filtered_options = self._filter_by_budget(filtered_options, user_preferences, people_number)
        
        # 对交通选项进行排序
        ranked_options = self._rank_transports(budget_filtered_options, full_itinerary, user_preferences, direction == 'return')
        
        # 返回最佳交通选择
        best_transport = ranked_options[0] if ranked_options else None
        
        # 输出best_transport的详细内容
        print(f"[TPC_AGENT][DEBUG] best_transport详细内容: {best_transport}")
        
        # 将规划结果填入完整行程参数
        if full_itinerary_param is not None:
            self._add_transport_to_itinerary(full_itinerary_param, best_transport, direction, full_itinerary)
        
        return best_transport
    
    def _add_transport_to_itinerary(self, full_itinerary, transport, direction, user_basic_info):
        """
        将交通信息添加到完整行程中
        
        Args:
            full_itinerary (dict): 完整行程规划参数
            transport (dict): 交通信息
            direction (str): 交通方向
            user_basic_info (dict): 用户基本信息
        """
        if transport is None:
            print(f"[TPC_AGENT][DEBUG] 无交通信息可添加到行程")
            return
            
        # 根据方向确定天数
        if direction == 'outbound':
            day_number = 1  # 去程通常在第一天
        else:
            day_number = full_itinerary['days']  # 返程通常在最后一天
        
        # 创建交通活动项
        activity = {
            "type": transport['type'],
            "TrainID": transport.get('TrainID'),
            "FlightID": transport.get('FlightID'),
            "start": transport.get('From') if 'From' in transport else transport.get('start'),
            "end": transport.get('To') if 'To' in transport else transport.get('end'),
            "price": transport.get('PerPersonCost', transport.get('price', 0)),
            "tickets": full_itinerary.get('people_number', 1),
            "cost": transport['cost'],
            "start_time": transport['BeginTime'],
            "end_time": transport['ArrivalTime'],
            "transports": [],
            "position": transport.get('From')
        }
   
        
        # 查找或创建对应的天
        day_exists = False
        for day_plan in full_itinerary['itinerary']:
            if day_plan['day'] == day_number:
                day_plan['activities'].append(activity)
                day_exists = True
                break
        
        # 如果天不存在，则创建新天
        if not day_exists:
            new_day = {
                "day": day_number,
                "activities": [activity]
            }
            full_itinerary['itinerary'].append(new_day)
            # 按天数排序
            full_itinerary['itinerary'].sort(key=lambda x: x['day'])
    
    def _calculate_duration(self, start_time, end_time):
        """
        计算交通时间间隔（小时）
        """
        # 使用工具类中的时间差计算函数
        from .tools.time import TimeTools
        time_tools = TimeTools()
        duration = time_tools.time_diff(start_time, end_time)
        return duration
    
    def _filter_by_preferences(self, transport_options, user_preferences, direction):
        """
        根据用户偏好过滤交通选项
        
        Args:
            transport_options (list): 可选的交通方式列表
            user_preferences (UserPreferences): 用户偏好设置
            direction (str): 交通方向，'outbound'表示去程，'return'表示返程
            
        Returns:
            list: 过滤后的交通选项
        """
        if not transport_options:
            return []
            
        filtered_options = transport_options.copy()
        
        # 根据avoid_modes和prefer_modes进行过滤
        transport_prefs = user_preferences.transport_preferences
        
        avoid_modes = []
        prefer_modes = []
        
        if direction == 'outbound':
            avoid_modes = transport_prefs.get('to_destination_avoid_modes', [])
            prefer_modes = transport_prefs.get('to_destination_prefer_modes', [])
        elif direction == 'return':
            avoid_modes = transport_prefs.get('return_avoid_modes', [])
            prefer_modes = transport_prefs.get('return_prefer_modes', [])
            
        # 过滤掉需要避免的交通方式
        if avoid_modes:
            filtered_options = [t for t in filtered_options if t['type'] not in avoid_modes]
            
        # 如果有偏好交通方式，则优先选择
        if prefer_modes:
            prefer_options = [t for t in filtered_options if t['type'] in prefer_modes]
            if prefer_options:
                return prefer_options
                
        return filtered_options
    
    def _filter_by_budget(self, transport_options, user_preferences, people_number):
        """
        根据预算约束过滤交通选项
        
        Args:
            transport_options (list): 可选的交通方式列表
            user_preferences (UserPreferences): 用户偏好设置
            people_number (int): 人数
            
        Returns:
            list: 过滤后的交通选项
        """
        if not transport_options:
            return []
            
        budget = user_preferences.budget_constraint.get('cross_city_transport_budget')
        
        if budget is None:
            # 没有预算限制，返回所有选项
            return transport_options
            
        # 根据总预算过滤（考虑人数）
        total_budget = float(budget) * people_number
        filtered_options = [t for t in transport_options if float(t.get('Cost', t.get('cost', 0))) <= total_budget]
        result = filtered_options if filtered_options else transport_options
        return result
    
    def _rank_transports(self, transport_options, full_itinerary, user_preferences, is_return=False):
        """
        对交通选项进行排序
        
        Args:
            transport_options (list): 可选的交通方式列表
            full_itinerary (dict): 包含用户基本信息的完整参数
            user_preferences (UserPreferences): 用户偏好设置
            is_return (bool): 是否为返程交通
            
        Returns:
            list: 排序后的交通选项
        """
        if not transport_options:
            return []
        
        # 检查用户是否有预算限制
        cross_city_budget = user_preferences.budget_constraint.get('cross_city_transport_budget')
        total_budget = user_preferences.budget_constraint.get('total_budget')
        
        # 如果是返程交通，按照出发时间从晚到早排序，选择最晚出发的
        if is_return:
            # 按出发时间从晚到早排序（最晚的在前）
            ranked_options = sorted(transport_options, key=lambda x: x['BeginTime'], reverse=True)
        else:
            # 去程交通排序策略
            if cross_city_budget is None and total_budget is None:
                # 如果没有预算限制（cross_city_transport_budget和total_budget都为空），优先考虑时间最短且到达最早的交通方式
                # 过滤掉跨天的交通方式（出发时间晚于结束时间）
                same_day_transports = [t for t in transport_options if t['BeginTime'] <= t['ArrivalTime']]
                # 如果没有同一天的交通方式，则使用所有交通方式
                transports_to_rank = same_day_transports if same_day_transports else transport_options
                # 按照持续时间优先，到达时间次之的顺序排序
                ranked_options = sorted(transports_to_rank, key=lambda x: (x['Duration'], x['ArrivalTime']))
            else:
                # 如果有任何预算限制，使用加权评分方法：成本越低、时间越短的优先级越高
                # 归一化成本和时间，避免因量纲不同导致的偏差
                costs = [float(t.get('Cost', t.get('cost', 0))) for t in transport_options]
                durations = [t['Duration'] for t in transport_options]
                
                min_cost = min(costs) if costs else 0
                max_cost = max(costs) if costs else 1
                min_duration = min(durations) if durations else 0
                max_duration = max(durations) if durations else 1
                
                # 避免除零错误
                cost_range = max_cost - min_cost if max_cost != min_cost else 1
                duration_range = max_duration - min_duration if max_duration != min_duration else 1
                
                # 计算综合得分：得分越低表示越好（成本低、时间短）
                def calculate_score(transport):
                    cost = float(transport.get('Cost', transport.get('cost', 0)))
                    normalized_cost = (cost - min_cost) / cost_range
                    normalized_duration = (transport['Duration'] - min_duration) / duration_range
                    # 成本权重0.6，时间权重0.4，可以根据需要调整
                    return 0.6 * normalized_cost + 0.4 * normalized_duration
                
                ranked_options = sorted(transport_options, key=calculate_score)
        
        return ranked_options