def _validate_and_fix(self, itinerary):
    """
    最后的验证和修复步骤
    """

    for day_plan in itinerary:
        activities = day_plan['activities']

        # === 修复1：时间连续性 ===
        for i in range(len(activities) - 1):
            curr = activities[i]
            next_act = activities[i + 1]

            # 确保下一个活动的开始时间 >= 当前活动结束时间
            if next_act['start_time'] < curr['end_time']:
                next_act['start_time'] = curr['end_time']

            # 如果有transport，调整其时间
            if 'transport' in next_act and next_act['transport']:
                transport = next_act['transport'][0]
                transport['start_time'] = curr['end_time']
                # 重新计算end_time
                duration = transport['distance'] / self._get_speed(transport['mode'])
                transport['end_time'] = self._add_time(
                    transport['start_time'],
                    duration
                )
                # 调整活动开始时间
                next_act['start_time'] = transport['end_time']

        # === 修复2：最后一天不要住宿 ===
        if day_plan['day'] == self.days:
            activities[:] = [a for a in activities
                             if a['type'] != 'accommodation']

        # === 修复3：确保活动顺序 ===
        activities.sort(key=lambda x: x['start_time'])

        # === 修复4：补充缺失的tickets字段 ===
        for act in activities:
            if act['type'] in ['train', 'airplane'] and 'tickets' not in act:
                act['tickets'] = self.people_num
            if act['type'] == 'attraction' and 'tickets' not in act:
                act['tickets'] = self.people_num

    return itinerary


def _get_speed(self, mode):
    """获取交通方式的速度（km/h）"""
    speeds = {
        'walk': 4,
        'metro': 30,
        'car': 40
    }
    return speeds.get(mode, 30)
