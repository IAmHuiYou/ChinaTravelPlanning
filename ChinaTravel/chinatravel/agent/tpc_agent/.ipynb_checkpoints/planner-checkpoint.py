import json
from datetime import datetime, timedelta
from .tpc_llm import TPCLLM

class Planner:
    def __init__(self, llm=None):
        if llm is None:
            self.llm = TPCLLM()
        else:
            self.llm = llm

    def plan(self, api_results, parse_result):
        """
        输入: api_results: API调用结果, parse_result: 解析器的完整输出结果
        输出: 标准化旅行方案JSON
        """
        # 1. 从解析结果中提取DSL信息
        dsl_list = parse_result.get("DSL", [])
        
        # 将DSL列表转换为字典形式
        dsl_dict = {}
        for constraint in dsl_list:
            if "==" in constraint:
                key, value = constraint.split("==")
                key = key.strip()
                value = value.strip()
                # 处理字符串值，去除引号
                if value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                elif value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                else:
                    # 尝试转换为数字
                    try:
                        value = int(value)
                    except ValueError:
                        try:
                            value = float(value)
                        except ValueError:
                            pass  # 保持为字符串
                dsl_dict[key] = value
        
        dsl = dsl_dict
        
        print(f"[TPC_AGENT][DEBUG][Planner] dsl: {dsl}")
        
        people_number = dsl.get("people_number", 2)
        start_city = dsl.get("start_city", "南京")
        target_city = dsl.get("target_city", "杭州")
        days = dsl.get("days", 2)
        # 2. 构造LLM prompt
        prompt = f"""
你是一个经验丰富、严谨的智能旅行规划助手，严格遵守只输出一个json的规范，不输出其他任何思考过程、解释内容。请根据用户需求DSL、API查询结果、下述约束和示例，生成满足所有约束的标准化旅行方案JSON。

【用户需求DSL】:
{json.dumps(dsl, ensure_ascii=False)}

【API查询结果】:
{json.dumps(api_results, ensure_ascii=False)}

【约束】:
1. 首末天必须有跨城交通，且TrainID、时间、票价等信息准确。
2. 景点/餐饮/住宿必须真实存在且不重复，且在开放时间内访问。
3. 活动顺序、时间连续、交通衔接合理。
4. 每天三餐安排合理，住宿连续，费用/票数/房间数正确。
5. 活动间如需跨地移动，需自动补全交通（walk/metro/taxi）。
6. 输出格式必须与示例完全一致。
7.在满足dsl的前提下，每天访问景点尽可能多，平均交通时间尽可能少，每天餐饮推荐数量尽可能多。
【输出示例】:
{{
    "people_number": 2,
    "start_city": "南京",
    "target_city": "杭州",
    "itinerary": [
        {{"day": 1, "activities": [ ... ]}},
        {{"day": 2, "activities": [ ... ]}}
    ]
}}

请严格按照上述格式输出JSON。
"""
        print(f"[TPC_AGENT][DEBUG][Planner] prompt: {prompt}")
        # 3. 调用LLM生成行程
        response = self.llm._get_response([
            {"role": "user", "content": prompt}
        ], one_line=False, json_mode=True, max_tokens=1024)
        print(f"[TPC_AGENT][DEBUG][Planner] LLM response: {response}")
        # 4. 解析LLM输出
        try:
            # 使用与parser.py相同的解析方式
            think_tag = response.find("```json")
            if think_tag != -1:
                response = response[think_tag + len("```json"):]
            
            json_start = response.find('{')
            if json_start != -1:
                bracket_count = 0
                in_string = False
                escape_next = False
                for i, char in enumerate(response[json_start:], json_start):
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
                                json_str = response[json_start:i + 1]
                                plan = json.loads(json_str)
                                print(f"[TPC_AGENT][DEBUG][Planner] plan: {plan}")
                                return plan
            raise ValueError("No valid JSON object found")
        except Exception as e:
            print(f"[TPC_AGENT][DEBUG][Planner] 解析LLM输出异常: {e}")
            # fallback: 返回空结构
            plan = {
                "people_number": people_number,
                "start_city": start_city,
                "target_city": target_city,
                "itinerary": []
            }
        print(f"[TPC_AGENT][DEBUG][Planner] plan: {plan}")
        return plan