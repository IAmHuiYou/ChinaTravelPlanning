import os
import sys
import json
import re

# 导入parser2模块，稍后实现
try:
    from . import parser2
except ImportError:
    parser2 = None


class Parser:
    def __init__(self, model_path=None, llm=None):
        self.llm = llm
        if self.llm is None:
            if model_path is None:
                model_path = "local_llm/Qwen3-4B"
            try:
                from transformers import AutoTokenizer, AutoModelForCausalLM
                self.tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
                self.model = AutoModelForCausalLM.from_pretrained(model_path, trust_remote_code=True)
            except ImportError as e:
                raise ImportError("请安装 transformers 库: pip install transformers") from e
            except Exception as e:
                raise RuntimeError(f"加载本地模型失败,请检查路径 {model_path}: {str(e)}") from e
        else:
            self.tokenizer = None
            self.model = None

    def extract_json_from_text(self, text):
        """
        从文本中提取JSON对象,支持多种格式:
        1. 纯JSON
        2. 包含``json代码块的文本
        3. 包含其他标记的文本

        改进点:
        - 更鲁棒的清理逻辑
        - 多种解析策略
        - 详细的调试日志
        - 处理中文引号
        """
        if not isinstance(text, str):
            text = str(text)

        original_text = text  # 保存原始文本用于调试

        # ===== 步骤1: 清理文本 =====
        #print(f"[Parser][DEBUG] 原始文本长度: {len(text)}")
        #print(f"[Parser][DEBUG] 原始文本前200字符: {text[:200]}")

        # 关键优化: 如果有 </think> 标签,只保留标签之后的内容
        if '</think>' in text:
            text = text.split('</think>', 1)[1]
            #print(f"[Parser][DEBUG] 只保留</think>标签之后的内容")
            #print(f"[Parser][DEBUG] 截取后长度: {len(text)}")

        # 移除调试前缀(如果没有think标签才需要)
        else:
            debug_prefixes = [
                '[TPC_AGENT][DEBUG][LLM] response:',
                '[DEBUG]',
                'Response:',
            ]
            for prefix in debug_prefixes:
                if text.startswith(prefix):
                    lines = text.split('\n')
                    text = '\n'.join(lines[1:])
                    print(f"[Parser][DEBUG] 移除前缀: {prefix}")
                    break

        # 移除代码块标记
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)

        # 替换中文引号为英文引号
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")

        #print(f"[Parser][DEBUG] 清理后文本长度: {len(text)}")
        #print(f"[Parser][DEBUG] 清理后文本前200字符: {text[:200]}")

        # ===== 步骤2: 尝试多种解析策略 =====

        # 策略1: 直接解析整个文本
        try:
            result = json.loads(text.strip())
            print(f"[Parser][DEBUG] ✓ 策略1成功: 直接解析")
            return result
        except json.JSONDecodeError as e:
            print(f"[Parser][DEBUG] ✗ 策略1失败: {e}")

        # 策略2: 查找第一个完整的JSON对象
        result = self._extract_json_by_bracket_matching(text)
        if result is not None:
            print(f"[Parser][DEBUG] ✓ 策略2成功: 括号匹配")
            return result

        # 策略3: 查找所有可能的JSON对象(从后往前)
        result = self._extract_json_reverse_search(text)
        if result is not None:
            print(f"[Parser][DEBUG] ✓ 策略3成功: 反向搜索")
            return result

        # 策略4: 尝试修复常见的JSON错误
        result = self._extract_json_with_repair(text)
        if result is not None:
            print(f"[Parser][DEBUG] ✓ 策略4成功: 错误修复")
            return result

        # 所有策略都失败
        print(f"[Parser][ERROR] 所有解析策略都失败")
        print(f"[Parser][ERROR] 原始文本:\n{original_text[:1000]}")
        return None

    def _extract_json_by_bracket_matching(self, text):
        """使用括号匹配提取JSON"""
        start_idx = text.find('{')
        if start_idx == -1:
            return None

        bracket_count = 0
        in_string = False
        escape_next = False

        for i in range(start_idx, len(text)):
            char = text[i]

            if escape_next:
                escape_next = False
                continue

            if char == '\\':
                escape_next = True
                continue

            if char == '"' and not escape_next:
                in_string = not in_string

            if not in_string:
                if char == '{':
                    bracket_count += 1
                elif char == '}':
                    bracket_count -= 1
                    if bracket_count == 0:
                        # 找到完整的JSON对象
                        json_str = text[start_idx:i + 1]
                        try:
                            return json.loads(json_str)
                        except json.JSONDecodeError as e:
                            #print(f"[Parser][DEBUG] 括号匹配找到JSON但解析失败: {e}")
                            # 继续查找下一个可能的JSON对象
                            continue

        return None

    def _extract_json_reverse_search(self, text):
        """从后往前搜索所有可能的JSON对象"""
        # 找到所有 { 的位置
        start_positions = [i for i, char in enumerate(text) if char == '{']

        # 从后往前尝试每个起始位置
        for start_idx in reversed(start_positions):
            bracket_count = 0
            in_string = False
            escape_next = False

            for i in range(start_idx, len(text)):
                char = text[i]

                if escape_next:
                    escape_next = False
                    continue

                if char == '\\':
                    escape_next = True
                    continue

                if char == '"' and not escape_next:
                    in_string = not in_string

                if not in_string:
                    if char == '{':
                        bracket_count += 1
                    elif char == '}':
                        bracket_count -= 1
                        if bracket_count == 0:
                            json_str = text[start_idx:i + 1]
                            try:
                                result = json.loads(json_str)
                                # 验证是否包含必需字段
                                if 'basic_info' in result or 'preferences' in result:
                                    return result
                            except json.JSONDecodeError:
                                break  # 这个起始位置不行,尝试下一个

        return None

    def _extract_json_with_repair(self, text):
        """尝试修复常见的JSON错误"""
        # 提取可能的JSON部分
        start_idx = text.find('{')
        end_idx = text.rfind('}')

        if start_idx == -1 or end_idx == -1 or start_idx >= end_idx:
            return None

        json_str = text[start_idx:end_idx + 1]

        # 常见错误修复
        repairs = [
            # 修复尾随逗号
            (r',(\s*[}\]])', r'\1'),
            # 修复单引号
            (r"'([^']*)'(\s*:)", r'"\1"\2'),
            # 修复未引用的键
            (r'(\{|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":'),
        ]

        for pattern, replacement in repairs:
            repaired = re.sub(pattern, replacement, json_str)
            try:
                result = json.loads(repaired)
                print(f"[Parser][DEBUG] 修复成功: {pattern}")
                return result
            except json.JSONDecodeError:
                continue

        return None

    def parse(self, user_input, user_preferences=None, tpc_agent=None, full_itinerary=None):
        """
        输入: 用户自然语言
        输出: 包含基本信息和偏好的字典
        """

        # ===== 优化后的System Prompt =====
        system_prompt = '''你是一个专业的旅游规划助手,负责理解游客需求并转换为结构化的JSON格式。

## 核心任务
将用户的自然语言需求转换为标准的JSON格式输出。

## 输出格式要求
你必须严格按照以下JSON Schema输出,不要添加任何其他文字、解释或思考过程:

```json
{
  "basic_info": {
    "people_number": <整数>,
    "start_city": "<城市名>",
    "target_city": "<城市名>",
    "days": <整数>
  },
  "preferences": {
    "attraction_constraints": {
      "must_visit": [<景点名列表>],
      "exclude": [<景点名列表>],
      "free_only": <true/false>,
      "preferred_types": [<类型列表>],
      "exclude_types": [<类型列表>]
    },
    "dining_preferences": {
      "cuisines": [<菜系列表>],
      "exclude_cuisines": [<菜系列表>],
      "must_try": [<餐厅名列表>],
      "dietary_restrictions": [<限制列表>],
      "local_cuisine_priority": <true/false>
    },
    "accommodation_preferences": {
      "preferred_areas": [<区域名列表>],
      "facilities": [<设施列表>],
      "hotel_type": "<类型或null>",
      "preferred_hotels": [<酒店名列表>],
      "exclude_hotels": [<酒店名列表>],
      "preferred_landmarks": [<地标列表>],
      "max_distance_to_landmark": <数字或null>
    },
    "transport_preferences": {
      "to_destination_avoid_modes": [<交通工具列表>],
      "return_avoid_modes": [<交通工具列表>],
      "to_destination_prefer_modes": [<交通工具列表>],
      "return_prefer_modes": [<交通工具列表>],
      "city_avoid_modes": [<交通工具列表>],
      "city_prefer_modes": [<交通工具列表>]
    },
    "time_preferences": {
      "attraction_duration_ranges": {},
      "attraction_arrival_constraints": {},
      "attraction_departure_constraints": {},
      "attraction_visit_time_windows": {},
      "restaurant_duration_ranges": {},
      "restaurant_arrival_constraints": {},
      "restaurant_departure_constraints": {},
      "restaurant_visit_time_windows": {},
      "hotel_duration_ranges": {},
      "hotel_check_in_constraints": {},
      "hotel_check_out_constraints": {},
      "hotel_visit_time_windows": {},
      "daily_time_windows": {
        "morning": ["08:00", "12:00"],
        "afternoon": ["14:00", "18:00"],
        "evening": ["19:00", "22:00"]
      },
      "preferred_visit_periods": [],
      "hotel_check_in": ["14:00", "16:00"],
      "hotel_check_out": ["10:00", "12:00"]
    },
    "budget_constraint": {
      "total_budget": <数字或null>,
      "accommodation_budget": <数字或null>,
      "food_budget": <数字或null>,
      "attraction_budget": <数字或null>,
      "cross_city_transport_budget": <数字或null>,
      "city_transport_budget": <数字或null>
    },
    "other_preferences": {
      "accessibility_required": <true/false>
    }
  }
}
```

## 重要规则
1. **只输出JSON**: 不要有任何其他文字、代码块标记或解释
2. **只输出提及的字段**：不输出没有提到的字段
3. **只提取明确信息**: 用户没有明确提到的偏好,不输出。
4. **数据类型严格**: 
   - 人数、天数、预算必须是数字
   - 布尔值使用true/false(小写)
   - 列表使用[]
   - 字符串使用双引号
5. **多语言处理**: 如果用户说英文，请在城市名、地点等中填入相应的中文字段，比如Chongqing,应写为重庆。
6. **人数计算规则**: 根据用户的描述提取人数，如用户提到"我和两个朋友"时应为3人，"我和两大一小"应为4人，只提到"我"时应为1人。
7. **模糊偏好映射**: 通过用户的对景点期望的描述映射成preferred_types，例如"历史感比较重的景点"映射为“历史古迹”，“艺术气息”映射为"美术馆/艺术馆"
## 可用选项参考

### 景点类型
['人文景观', '文化旅游区', '自然风光', '历史古迹', '商业街区', '公园', '博物馆/纪念馆', '美术馆/艺术馆', '大学校园', '游乐园/体育娱乐', '红色景点', '磁浮列车']

### 菜系类型
['西藏菜', '东北菜', '云南菜', '其他', '江浙菜', '其他中餐', '创意菜', '日本料理', '小吃', '酒吧/酒馆', '闽菜', '川菜', '新疆菜', '烧烤', '本帮菜', '东南亚菜', '西餐', '海鲜', '火锅', '韩国料理', '清真菜', '北京菜', '湖北菜', '徽菜', '农家菜', '素食', '快餐简餐', '自助餐', '茶馆/茶室', '面包甜点', '粤菜', '咖啡店', '湘菜', '海鲜', '亚洲菜', '鲁菜', '拉美料理', '台湾菜', '中东料理', '西北菜', '中餐']

### 酒店设施
['停车场', '免费停车', '桑拿', '多功能厅', '泳池', '机器人服务', '窗外好景', 'Boss推荐', '儿童乐园', '充电桩', '管家服务', 'SPA', '智能马桶', '棋牌室', '洗衣房', '空调', '私人泳池', '智能客控', '24小时前台', '别墅', '动人夜景', '历史名宅', '园林建筑', '提前入园', '行政酒廊', '钓鱼', '日光浴场', '网红泳池']

### 酒店类型
['单床房', '双床房', '山景房', '江河景房', '家庭房', '影音房', '情侣房', '电竞房', '湖景房', '民宿', '公寓']

### 交通工具
['airplane', 'train', 'taxi', 'walk', 'metro']

## 示例

用户输入: "我们2个人从北京去成都玩5天,预算1万,想去宽窄巷子和大熊猫基地,喜欢吃川菜"

输出:
```json
{
  "basic_info": {
    "people_number": 2,
    "start_city": "北京",
    "target_city": "成都",
    "days": 5
  },
  "preferences": {
    "attraction_constraints": {
      "must_visit": ["宽窄巷子", "大熊猫基地"]
    },
    "dining_preferences": {
      "cuisines": ["川菜"]
    }
  }
}
```
'''

        user_prompt = f"用户需求: {user_input}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        if self.llm is not None:
            response = self.llm._get_response(messages, one_line=False, json_mode=True)

            #print(f"[TPC_AGENT][DEBUG][Parser] LLM原始响应:\n{response[:500]}...")

            try:
                # 提取JSON
                parsed_json = self.extract_json_from_text(response)

                if parsed_json is None:
                    # 不再报错，而是调用parser2.parse
                    if parser2 is not None:
                        print("[TPC_AGENT][DEBUG][Parser] 调用parser2进行解析")
                        parser2_instance = parser2.Parser(model_path=None, llm=self.llm)
                        return parser2_instance.parse(user_input, user_preferences, None, full_itinerary)
                    else:
                        raise ValueError("无法从响应中提取有效的JSON")

                #print(f"[TPC_AGENT][DEBUG][Parser] 成功提取JSON")

                # 提取基本信息
                basic_info = parsed_json.get('basic_info', {})

                # 验证基本信息
                if not all(k in basic_info for k in ['people_number', 'start_city', 'target_city', 'days']):
                   # print(f"[TPC_AGENT][WARNING][Parser] 基本信息不完整,尝试正则提取")
                    basic_info = self.extract_basic_info_with_regex(user_input)

                # 更新 full_itinerary
                if full_itinerary is not None:
                    full_itinerary['people_number'] = basic_info.get('people_number')
                    full_itinerary['start_city'] = basic_info.get('start_city')
                    full_itinerary['target_city'] = basic_info.get('target_city')
                    full_itinerary['days'] = basic_info.get('days')

                # 提取偏好
                parsed_preferences = parsed_json.get('preferences', {})

                # 更新用户偏好
                if user_preferences is not None and parsed_preferences:
                    user_preferences.update_preferences(parsed_preferences)

                # 合并结果
                result = {**basic_info}
                if parsed_preferences:
                    result.update(parsed_preferences)

                print(f"[TPC_AGENT][DEBUG][Parser] 解析成功")
                print(f"  基本信息: {basic_info}")
                print(f"  偏好数量: {len(parsed_preferences)} 个类别")
                # 输出提取的偏好信息
                if parsed_preferences:
                    print(f"[TPC_AGENT][DEBUG][Parser] 提取的偏好信息:")
                    for category, prefs in parsed_preferences.items():
                        print(f"    {category}: {prefs}")

                return result

            except Exception as e:
                print(f"[TPC_AGENT][ERROR][Parser] JSON解析失败: {e}")
                print(f"[TPC_AGENT][DEBUG][Parser] 错误详情: {str(e)}")
                import traceback
                traceback.print_exc()

                # Fallback: 使用正则表达式
                print(f"[TPC_AGENT][WARNING][Parser] 使用正则表达式fallback")
                basic_info = self.extract_basic_info_with_regex(user_input)

                # 更新 full_itinerary
                if full_itinerary is not None:
                    full_itinerary['people_number'] = basic_info.get('people_number')
                    full_itinerary['start_city'] = basic_info.get('start_city')
                    full_itinerary['target_city'] = basic_info.get('target_city')
                    full_itinerary['days'] = basic_info.get('days')

                return basic_info

        # 如果没有LLM,直接使用正则表达式
        return self.extract_basic_info_with_regex(user_input)

    def extract_basic_info_with_regex(self, user_input):
        """
        使用正则表达式从用户输入中提取基本信息(Fallback方法)
        """
        if not isinstance(user_input, str):
            user_input = str(user_input)

        # 提取人数
        people_match = re.search(r'(\d+)\s*[个]?人', user_input)
        people_number = int(people_match.group(1)) if people_match else None

        # 提取出发地和目的地
        route_match = re.search(r'从(.+?)(?:去|到|出发到)(.+?)(?:玩|旅游|旅行)', user_input)
        if route_match:
            start_city = route_match.group(1).strip()
            target_city = route_match.group(2).strip()
        else:
            start_city = None
            target_city = None

        # 提取天数
        days_match = re.search(r'(\d+)\s*天', user_input)
        days = int(days_match.group(1)) if days_match else None

        return {
            'people_number': people_number,
            'start_city': start_city,
            'target_city': target_city,
            'days': days
        }