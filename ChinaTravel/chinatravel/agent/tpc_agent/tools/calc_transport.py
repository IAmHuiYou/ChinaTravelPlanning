def _calc_transport(self, start, end, start_time):
    """
    城市内交通计算

    实际应调用：goto(city, start, end, start_time, mode)
    这里用启发式估算
    """

    if start == end:
        return {
            'start': start,
            'end': end,
            'mode': 'walk',
            'start_time': start_time,
            'end_time': start_time,
            'cost': 0,
            'distance': 0,
            'duration': 0
        }

    # === 估算距离（实际应该用坐标计算或调用API）===
    distance = self._estimate_distance(start, end)

    # === 选择交通方式 ===
    if distance < 1:
        mode = 'walk'
        speed = 4  # km/h
        cost = 0
    elif distance < 10:
        mode = 'metro'
        speed = 30  # km/h (含换乘)
        cost = 4 * self.people_num
    else:
        mode = 'car'
        speed = 40  # km/h
        cost = distance * 2.5  # 打车单价

    duration = distance / speed  # 小时
    end_time = self._add_time(start_time, duration)

    return {
        'start': start,
        'end': end,
        'mode': mode,
        'start_time': start_time,
        'end_time': end_time,
        'cost': round(cost, 2),
        'distance': round(distance, 1),
        'duration': duration
    }


def _estimate_distance(self, start, end):
    """
    距离估算（如果有经纬度，用haversine公式）
    """
    # 从数据中查找坐标
    start_loc = self._get_location(start)
    end_loc = self._get_location(end)

    if start_loc and end_loc:
        # Haversine公式
        from math import radians, cos, sin, asin, sqrt

        lat1, lon1 = radians(start_loc['lat']), radians(start_loc['lon'])
        lat2, lon2 = radians(end_loc['lat']), radians(end_loc['lon'])

        dlon = lon2 - lon1
        dlat = lat2 - lat1
        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        c = 2 * asin(sqrt(a))
        km = 6371 * c

        return km
    else:
        # fallback：随机估算
        return random.uniform(2, 15)
