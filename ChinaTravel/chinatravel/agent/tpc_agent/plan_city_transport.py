class CityTransportPlanner:
    """
    市内交通规划器
    负责根据起点、终点和用户偏好规划市内交通方式
    """

    def __init__(self, day_planner=None):
        """
        初始化市内交通规划器
        
        Args:
            day_planner (DayPlanner): 日行程规划器实例（可选）
        """
        self.day_planner = day_planner

    def plan_transport(self, env, city, start_location, end_location, start_time, user_preferences=None):
        """
        规划市内交通方式
        
        Args:
            env: 环境对象，用于调用goto函数获取交通信息
            city (str): 城市名称
            start_location (str): 起点位置
            end_location (str): 终点位置
            start_time (str): 出发时间，格式'HH:MM'
            user_preferences (UserPreferences): 用户偏好设置
            
        Returns:
            dict: 最佳交通方式详情
        """
        print(f"[TPC_AGENT][DEBUG] 开始规划市内交通: 从 {start_location} 到 {end_location}, 时间 {start_time}, 城市 {city}")
        
        # 如果起点和终点相同，则不需要交通
        if start_location == end_location:
            # 步行按人数计算tickets
            people_count = self.day_planner.people_num if self.day_planner and self.day_planner.people_num else 1
            result = {
                'start': start_location,
                'end': end_location,
                'mode': 'walk',
                'start_time': start_time,
                'end_time': start_time,
                'price': 0,
                'cost': 0,
                'distance': 0
            }
            print(f"[TPC_AGENT][DEBUG] 起点和终点相同，无需交通: {result}")
            return result
        
        # 首先检查距离，如果距离小于1公里，直接使用步行
        # 使用walk方式获取两点间的交通信息，从中提取距离
        distance = 0  # 默认距离为0
        walk_result = env(f"goto('{city}', '{start_location}', '{end_location}', '{start_time}', 'walk')")
        if walk_result["success"] and walk_result["data"] != "No solution":
            data_list = walk_result["data"] if isinstance(walk_result["data"], list) else [walk_result["data"]]
            option = data_list[0]
            if isinstance(option, dict) and 'distance' in option:
                distance = option['distance']
                #print(f"[TPC_AGENT][DEBUG] 两点间距离: {distance} 公里")
                # 如果距离小于1公里，直接规划步行
                if distance < 1.0:
                    # 步行按人数计算tickets
                    people_count = self.day_planner.people_num if self.day_planner and self.day_planner.people_num else 1
                    price = option['cost']
                    transport_option = {
                        'start': start_location,
                        'end': end_location,
                        'mode': 'walk',
                        'start_time': start_time,
                        'end_time': option['end_time'],
                        'price': price,
                        'cost': price * people_count,
                        'distance': option['distance'],
                        'duration': self._time_to_hours(option['end_time']) - self._time_to_hours(start_time)
                    }
                    print(f"[TPC_AGENT][DEBUG] 距离小于1公里，直接使用步行: {transport_option}")
                    return transport_option
        
        # 获取所有可用的交通方式
        transport_modes = ['walk', 'metro', 'taxi']  # 使用taxi调用goto函数
        
        # 如果没有特定偏好且没有预算限制，且距离超过2公里，则不考虑步行
        if (not user_preferences or 
            (not user_preferences.transport_preferences.get('city_prefer_modes') and
             not user_preferences.transport_preferences.get('city_avoid_modes') and
             not user_preferences.budget_constraint.get('total_budget') and
             not user_preferences.budget_constraint.get('city_transport_budget')) and
            distance > 2.0):
            #print(f"[TPC_AGENT][DEBUG] 没有特定偏好且无预算限制，距离({distance}公里)超过2公里，不考虑步行方式")
            transport_modes = ['metro', 'taxi']
        
        transport_options = []
        
        for mode in transport_modes:
            #print(f"[TPC_AGENT][DEBUG] 尝试交通方式: {mode}")
            # 调用goto函数时使用正确的交通方式名称
            actual_mode = 'taxi' if mode == 'car' else mode
            goto_command = f"goto('{city}', '{start_location}', '{end_location}', '{start_time}', '{actual_mode}')"
            #print(f"[TPC_AGENT][DEBUG] 调用env函数的参数: {goto_command}")
            result = env(goto_command)
            #print(f"[TPC_AGENT][DEBUG] env调用结果 - 成功: {result['success']}")
            
            # 检查result是否为EnvOutput对象并包含data属性
            if result["success"]:
                # 获取data，可能是字符串"No solution"或其他格式
                data = result["data"]  # 使用索引访问而不是get方法
                #print(f"[TPC_AGENT][DEBUG] 数据类型: {type(data)}, 数据内容: {data}")
                
                # 检查是否为"No solution"
                if isinstance(data, str) and data == "No solution":
                   # print(f"[TPC_AGENT][DEBUG] {mode}交通方式无解决方案")
                    continue
                    
                # 检查data是否存在且不为空
                if data and not (isinstance(data, list) and len(data) == 0):
                    # 对于地铁，我们需要处理完整的交通信息（步行+地铁+步行）
                    if mode == 'metro':
                        # 确保data是列表格式
                        transports = data if isinstance(data, list) else [data]
                       # print(f"[TPC_AGENT][DEBUG] 地铁交通信息详情: {transports}")
                        
                        # 为每段交通添加price字段
                        for transport in transports:
                            if 'cost' in transport and 'tickets' in transport:
                                transport['price'] = transport['cost'] / transport['tickets']
                            elif 'cost' in transport:
                                # 默认每段交通的tickets为1
                                transport['price'] = transport['cost']
                                transport['tickets'] = transport.get('tickets', 1)
                        
                        # 计算总费用、总距离和最终结束时间
                        try:
                            total_cost = sum(t['cost'] for t in transports)
                            total_distance = sum(t['distance'] for t in transports)
                            end_time = transports[-1]['end_time'] if transports else start_time
                            
                            # 地铁按人数计算
                            people_count = self.day_planner.people_num if self.day_planner and self.day_planner.people_num else 1
                            metro_option = {
                                'start': start_location,
                                'end': end_location,
                                'mode': mode,
                                'start_time': start_time,
                                'end_time': end_time,
                                'price': total_cost / people_count,  # 单张地铁票价格
                                'tickets': people_count,
                                'cost': total_cost,
                                'distance': total_distance,
                                'duration': self._time_to_hours(end_time) - self._time_to_hours(start_time),
                                'transports': transports  # 添加这行以保持一致性
                            }
                            transport_options.append(metro_option)
                            #print(f"[TPC_AGENT][DEBUG] 处理后的地铁选项: {metro_option}")
                        except (KeyError, TypeError) as e:
                            print(f"[TPC_AGENT][DEBUG] 处理地铁数据时出错: {e}")
                            pass
                    else:
                        # 对于步行和出租车，只有一段行程
                        data_list = data if isinstance(data, list) else [data]
                        option = data_list[0]
                        # 确保option是字典类型
                        if isinstance(option, dict):
                            try:
                                price = option['cost']
                                
                                # 根据交通方式设置相应的数量字段
                                if mode == 'taxi':
                                    # 出租车最多4人一辆车
                                    people_count = self.day_planner.people_num if self.day_planner and self.day_planner.people_num else 1
                                    cars_needed = (people_count + 3) // 4  # 向上取整
                                    transport_option = {
                                        'start': start_location,
                                        'end': end_location,
                                        'mode': 'taxi',
                                        'start_time': start_time,
                                        'end_time': option['end_time'],
                                        'price': price,  # 单辆车的价格
                                        'cost': price * cars_needed,  # 总费用
                                        'distance': option['distance'],
                                        'duration': self._time_to_hours(option['end_time']) - self._time_to_hours(start_time),
                                        'cars': cars_needed
                                    }
                                    #print(f"[TPC_AGENT][DEBUG] taxi选项详情 - 人数: {people_count}, 需要车辆: {cars_needed}, 单价: {option['cost']}, 总费用: {transport_option['cost']}")
                                else:
                                    # 步行按人数计算
                                    people_count = self.day_planner.people_num if self.day_planner and self.day_planner.people_num else 1
                                    transport_option = {
                                        'start': start_location,
                                        'end': end_location,
                                        'mode': mode,
                                        'start_time': start_time,
                                        'end_time': option['end_time'],
                                        'price': price,
                                        'cost': price * people_count,
                                        'distance': option['distance'],
                                        'duration': self._time_to_hours(option['end_time']) - self._time_to_hours(start_time),
                                        'tickets': people_count
                                    }
                                transport_options.append(transport_option)
                                #print(f"[TPC_AGENT][DEBUG] {mode}选项: {transport_option}")
                            except (KeyError, TypeError) as e:
                                print(f"[TPC_AGENT][DEBUG] 处理{mode}数据时出错: {e}")
                                pass
                        else:
                            print(f"[TPC_AGENT][DEBUG] {mode}选项数据不是字典类型: {type(option)}")
                            pass
                else:
                    print(f"[TPC_AGENT][DEBUG] {mode}交通方式无有效数据")
                    pass
            else:
                print(f"[TPC_AGENT][DEBUG] 无法获取 {mode} 交通信息")
                pass
        
        # 如果没有可用的交通方式，返回空
        if not transport_options:
            print(f"[TPC_AGENT][DEBUG] 没有可用的交通方式")
            return None
            
        #print(f"[TPC_AGENT][DEBUG] 所有交通选项: {transport_options}")
            
        # 根据用户偏好选择交通方式
        if user_preferences and user_preferences.transport_preferences.get('city_prefer_modes'):
            preferred_modes = user_preferences.transport_preferences['city_prefer_modes']
            print(f"[TPC_AGENT][DEBUG] 用户偏好交通方式: {preferred_modes}")
            for mode in preferred_modes:
                # 处理用户偏好中的car/taxi映射
                search_mode = 'taxi' if mode == 'car' else mode
                for option in transport_options:
                    # 确保option是字典类型
                    if isinstance(option, dict) and option.get('mode') == search_mode:
                        print(f"[TPC_AGENT][DEBUG] 根据用户偏好选择交通方式: {option}")
                        return option
        
        # 根据避免的交通方式过滤
        if user_preferences and user_preferences.transport_preferences.get('city_avoid_modes'):
            avoid_modes = user_preferences.transport_preferences['city_avoid_modes']
            #print(f"[TPC_AGENT][DEBUG] 用户避免的交通方式: {avoid_modes}")
            # 处理避免交通方式中的car/taxi映射
            mapped_avoid_modes = []
            for mode in avoid_modes:
                if mode == 'car':
                    mapped_avoid_modes.append('taxi')
                else:
                    mapped_avoid_modes.append(mode)
            
            transport_options = [opt for opt in transport_options if opt['mode'] not in mapped_avoid_modes]
            #print(f"[TPC_AGENT][DEBUG] 过滤后的交通选项: {transport_options}")
            
            # 如果过滤后没有选项了，则恢复所有选项
            if not transport_options:
                print(f"[TPC_AGENT][DEBUG] 过滤后没有可用选项，恢复所有选项")
                transport_options = []
                for mode in transport_modes:
                    # 调用goto函数时使用正确的交通方式名称
                    actual_mode = 'taxi' if mode == 'car' else mode
                    goto_command = f"goto('{city}', '{start_location}', '{end_location}', '{start_time}', '{actual_mode}')"
                    #print(f"[TPC_AGENT][DEBUG] 调用env函数的参数: {goto_command}")
                    result = env(goto_command)
                    # 增加错误检查
                    if result["success"]:
                        # 获取data，可能是字符串"No solution"或其他格式
                        data = result["data"]  # 使用索引访问而不是get方法
                        
                        # 检查是否为"No solution"
                        if isinstance(data, str) and data == "No solution":
                            continue
                            
                        # 检查data是否存在且不为空
                        if data and not (isinstance(data, list) and len(data) == 0):
                            if mode == 'metro':
                                transports = data if isinstance(data, list) else [data]
                                # 为每段交通添加price字段
                                for transport in transports:
                                    if 'cost' in transport and 'tickets' in transport:
                                        transport['price'] = transport['cost'] / transport['tickets']
                                    elif 'cost' in transport:
                                        # 默认每段交通的tickets为1
                                        transport['price'] = transport['cost']
                                        transport['tickets'] = transport.get('tickets', 1)
                                try:
                                    total_cost = sum(t['cost'] for t in transports)
                                    total_distance = sum(t['distance'] for t in transports)
                                    end_time = transports[-1]['end_time'] if transports else start_time
                                    # 地铁按人数计算
                                    people_count = self.day_planner.people_num if self.day_planner and self.day_planner.people_num else 1
                                    metro_option = {
                                        'start': start_location,
                                        'end': end_location,
                                        'mode': mode,
                                        'start_time': start_time,
                                        'end_time': end_time,
                                        'price': total_cost / people_count,  # 单张地铁票价格
                                        'tickets': people_count,
                                        'cost': total_cost,
                                        'distance': total_distance,
                                        'duration': self._time_to_hours(end_time) - self._time_to_hours(start_time),
                                        'transports': transports  # 添加这行以保持一致性
                                    }
                                    transport_options.append(metro_option)
                                except (KeyError, TypeError) as e:
                                    print(f"[TPC_AGENT][DEBUG] 恢复过程中处理地铁数据时出错: {e}")
                                    pass
                            else:
                                data_list = data if isinstance(data, list) else [data]
                                option = data_list[0]
                                # 确保option是字典类型
                                if isinstance(option, dict):
                                    try:
                                        price = option['cost']
                                        
                                        # 根据交通方式设置相应的数量字段
                                        if mode == 'taxi':
                                            # 出租车最多4人一辆车
                                            people_count = self.day_planner.people_num if self.day_planner and self.day_planner.people_num else 1
                                            cars_needed = (people_count + 3) // 4  # 向上取整
                                            transport_option = {
                                                'start': start_location,
                                                'end': end_location,
                                                'mode': 'taxi',  # 输出时使用taxi而不是car
                                                'start_time': start_time,
                                                'end_time': option['end_time'],
                                                'price': price,  # 单辆车的价格
                                                'cost': price * cars_needed,  # 总费用
                                                'distance': option['distance'],
                                                'duration': self._time_to_hours(option['end_time']) - self._time_to_hours(start_time),
                                                'cars': cars_needed
                                            }
                                            print(f"[TPC_AGENT][DEBUG] 恢复过程中taxi选项详情 - 人数: {people_count}, 需要车辆: {cars_needed}, 单价: {option['cost']}, 总费用: {transport_option['cost']}")
                                        else:
                                            # 步行按人数计算
                                            people_count = self.day_planner.people_num if self.day_planner and self.day_planner.people_num else 1
                                            transport_option = {
                                                'start': start_location,
                                                'end': end_location,
                                                'mode': mode,
                                                'start_time': start_time,
                                                'end_time': option['end_time'],
                                                'price': price,
                                                'cost': price * people_count,
                                                'distance': option['distance'],
                                                'duration': self._time_to_hours(option['end_time']) - self._time_to_hours(start_time),
                                                'tickets': people_count
                                            }
                                            
                                        transport_options.append(transport_option)
                                    except (KeyError, TypeError) as e:
                                        print(f"[TPC_AGENT][DEBUG] 恢复过程中处理{mode}数据时出错: {e}")
                                        pass
        
        # 如果没有特定偏好，则根据时间和成本综合考虑（权重各0.5）选择最优方式
        # 归一化成本和时间，然后计算综合得分
        best_option = self._select_best_option(transport_options)
       # print(f"[TPC_AGENT][DEBUG] 最佳交通选项: {best_option}")
        
        return best_option

    def _time_to_hours(self, time_str):
        """
        将时间字符串转换为小时数
        
        Args:
            time_str (str): 时间字符串，格式'HH:MM'
            
        Returns:
            float: 小时数
        """
        hours, minutes = map(int, time_str.split(':'))
        return hours + minutes / 60.0

    def _select_best_option(self, transport_options):
        """
        根据时间和成本综合考虑选择最佳交通方式（权重各0.5）
        
        Args:
            transport_options (list): 交通方式选项列表
            
        Returns:
            dict: 最佳交通方式
        """
        #print(f"[TPC_AGENT][DEBUG] 选择最佳交通选项，选项数: {len(transport_options)}")
        
        if not transport_options:
            return None
            
        # 如果只有一个选项，直接返回
        if len(transport_options) == 1:
            option = transport_options[0]
            # 确保option是字典类型
            if isinstance(option, dict):
                print(f"[TPC_AGENT][DEBUG] 只有一个选项，直接返回")
                return option
            else:
                print(f"[TPC_AGENT][DEBUG] 唯一选项不是字典类型: {type(option)}")
                return None
            
        # 过滤掉非字典类型的选项
        valid_options = [opt for opt in transport_options if isinstance(opt, dict) and 'cost' in opt and 'duration' in opt]
        if not valid_options:
            print(f"[TPC_AGENT][DEBUG] 没有有效的选项")
            return None
            
        # 找到最小和最大成本、时间，用于归一化
        try:
            min_cost = min(opt['cost'] for opt in valid_options)
            max_cost = max(opt['cost'] for opt in valid_options)
            min_duration = min(opt['duration'] for opt in valid_options)
            max_duration = max(opt['duration'] for opt in valid_options)
        except (KeyError, TypeError) as e:
            print(f"[TPC_AGENT][DEBUG] 计算最值时出错: {e}")
            return None
        
        print(f"[TPC_AGENT][DEBUG] 成本范围: {min_cost} - {max_cost}, 时间范围: {min_duration} - {max_duration}")
        
        # 防止除零错误
        cost_range = max_cost - min_cost if max_cost != min_cost else 1
        duration_range = max_duration - min_duration if max_duration != min_duration else 1
        
        # 计算每个选项的综合得分（时间权重0.8，成本权重0.2），得分越低越好
        best_option = None
        best_score = float('inf')
        
        for option in valid_options:
            try:
                # 归一化成本和时间
                normalized_cost = (option['cost'] - min_cost) / cost_range
                normalized_duration = (option['duration'] - min_duration) / duration_range
                
                # 计算综合得分（时间权重0.8，成本权重0.2）
                score = 0.2 * normalized_cost + 0.8 * normalized_duration
               # print(f"[TPC_AGENT][DEBUG] 交通方式 {option['mode']} - 成本: {option['cost']}, 时间: {option['duration']:.2f}, 得分: {score:.2f}")
                
                if score < best_score:
                    best_score = score
                    best_option = option
            except (KeyError, TypeError) as e:
                print(f"[TPC_AGENT][DEBUG] 处理选项时出错: {e}, 选项: {option}")
                continue
                
        #print(f"[TPC_AGENT][DEBUG] 选择得分最低的选项: {best_option}")
        
        # 特别输出car选项的详细信息
        car_options = [opt for opt in valid_options if opt.get('mode') == 'car']
        for car_option in car_options:
            print(f"[TPC_AGENT][DEBUG] car选项详细信息: {car_option}")
            pass
            
        return best_option
