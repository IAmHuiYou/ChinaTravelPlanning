class TimeTools:
    """时间处理工具类"""

    def add_time(self, time_str, hours):
        """时间加法：'14:30' + 2.5 → '17:00'"""
        from datetime import datetime, timedelta

        h, m = map(int, time_str.split(':'))
        dt = datetime(2024, 1, 1, h, m)
        dt += timedelta(hours=hours)
        return dt.strftime('%H:%M')

    def subtract_time(self, time_str, hours):
        """时间减法"""
        from datetime import datetime, timedelta

        h, m = map(int, time_str.split(':'))
        dt = datetime(2024, 1, 1, h, m)
        dt -= timedelta(hours=hours)
        return dt.strftime('%H:%M')

    def time_diff(self, start_time, end_time):
        """计算时间差（小时），处理跨天情况"""
        from datetime import datetime, timedelta

        h1, m1 = map(int, start_time.split(':'))
        h2, m2 = map(int, end_time.split(':'))

        # 创建datetime对象
        dt1 = datetime(2024, 1, 1, h1, m1)
        dt2 = datetime(2024, 1, 1, h2, m2)

        # 如果结束时间小于开始时间，说明跨天了
        if dt2 < dt1:
            dt2 += timedelta(days=1)

        # 计算差值并转换为小时
        diff = (dt2 - dt1).total_seconds() / 3600
        return diff

    def is_attraction_open(self, attr, time_str):
        """检查景点是否开放"""
        if not attr['opentime'] or not attr['endtime']:
            return True  # 没有营业时间限制

        h, m = map(int, time_str.split(':'))
        current_minutes = h * 60 + m

        open_h, open_m = map(int, attr['opentime'].split(':'))
        close_h, close_m = map(int, attr['endtime'].split(':'))

        open_minutes = open_h * 60 + open_m
        close_minutes = close_h * 60 + close_m

        return open_minutes <= current_minutes <= close_minutes

    def is_restaurant_open(self, rest, time_str):
        """检查餐厅是否营业"""
        return self.is_attraction_open(rest, time_str)