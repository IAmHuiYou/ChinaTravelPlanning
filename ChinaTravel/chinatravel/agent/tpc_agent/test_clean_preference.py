import json
from UserPreferences import UserPreferences
from parser import Parser

def test_clean_preference():
    # 创建UserPreferences实例
    user_prefs = UserPreferences()
    
    # 创建Parser实例
    parser = Parser()
    
    # 测试用户输入
    user_input = "我们2个人从北京去成都玩5天，想去宽窄巷子和大熊猫基地，必须吃新街口附近的烤肉店"
    
    # 模拟完整行程字典
    full_itinerary = {
        "people_number": None,
        "start_city": None,
        "target_city": None,
        "days": None,
        "itinerary": []
    }
    
    # 调用parser解析
    print("开始解析用户输入...")
    result = parser.parse(user_input, user_prefs, None, full_itinerary)
    
    print("\n解析结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    print("\n清洗后的用户偏好:")
    print("必去景点:", user_prefs.attraction_constraints['must_visit'])
    print("必吃餐厅:", user_prefs.dining_preferences['must_try'])
    print("偏好区域:", user_prefs.accommodation_preferences['preferred_areas'])

if __name__ == "__main__":
    test_clean_preference()