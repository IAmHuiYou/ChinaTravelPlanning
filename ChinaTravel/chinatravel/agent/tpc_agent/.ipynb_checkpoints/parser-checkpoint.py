import os
import sys
import json


class Parser:
    def __init__(self, model_path=None, llm=None):
        self.llm = llm
        if self.llm is None:
            if model_path is None:
                # 默认模型路径
                model_path = "/root/tpc_project/local_llm/Qwen3-4B"
            try:
                from transformers import AutoTokenizer, AutoModelForCausalLM
                self.tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
                self.model = AutoModelForCausalLM.from_pretrained(model_path, trust_remote_code=True)
            except ImportError as e:
                raise ImportError("请安装 transformers 库: pip install transformers") from e
            except Exception as e:
                raise RuntimeError(f"加载本地模型失败，请检查路径 {model_path}: {str(e)}") from e
        else:
            self.tokenizer = None
            self.model = None

    def parse(self, user_input):
        """
        输入: 用户自然语言
        输出: {"dsl": ..., "functions": ...}
        """
        system_prompt = '''你是一个经验丰富、严谨的DSL专家，严格遵守只输出一个json的规范，不输出其他任何思考过程、解释内容。你擅长将用户的旅行需求转化为DSL语言，并找出需要调用的api，填入相关参数。

规则：
1. DSL 约束条件必须遵循 DSL 语法：变量、not、and/or、比较（<, >, ==）、算术（+，-，*，/）、属性（cost(var)）、关系（dist(expr1, expr2)）、效果（var = expr）、集合操作（union/inter/diff）、枚举（enumerate）、条件（when）。
2. DSL 表达式不得包含自然语言，只能使用 DSL 语法表达式。 
3. 函数调用必须使用提供的API，所有调用必须是 Python 函数字符串格式。 
4. 如果确切参数未知，使用占位符 `<city>`、`<point>`、`<cuisine_type>`、`<restaurant_name>`、`<start_time>` 等。 
5. 始终同时输出 DSL 和 Functions 字段（即使为空也要返回 []）。
6. Functions 必须严格符合 WorldEnv API 调用格式。
7. 不要添加解释、注释或自然语言。
8. 保证是合法 JSON，不要有多余逗号。
9.必须列出**完成规划所需的全部 API 调用**，包括但不限于：景点、住宿、餐饮、交通。 

### 可用 API 列表（WorldEnv 封装）

- attractions_keys(city: str)  
  返回景点数据的 (key, type) 列表  
  示例：`env("attractions_keys('上海')")`

- attractions_select(city: str, key: str, func: Callable)  
  按字段过滤景点  
  示例：`env("attractions_select('上海', 'type', lambda x: x == '公园')")`

- accommodations_keys(city: str)  
  返回住宿数据的 (key, type) 列表  
  示例：`env("accommodations_keys('上海')")`

- accommodations_select(city: str, key: str, func: Callable)  
  按字段过滤住宿  
  示例：`env("accommodations_select('上海', 'name', lambda x: x == '桔子水晶酒店')")`

- restaurants_keys(city: str)  
  返回餐饮数据的 (key, type) 列表  
  示例：`env("restaurants_keys('上海')")`

- restaurants_select(city: str, key: str, func: Callable)  
  按字段过滤餐厅  
  示例：`env("restaurants_select('上海', 'cuisine', lambda x: x == '川菜')")`

- restaurants_cuisine(city: str)  
  返回城市餐饮类型  
  示例：`env("restaurants_cuisine('上海')")`

- intercity_transport_select(start_city: str, end_city: str, intercity_type: str, earliest_leave_time: str)  
  查询城市间交通（train/airplane）  
  示例：`env("intercity_transport_select('南京', '杭州', 'train', '08:00')")`

- goto(city: str, start: str, end: str, start_time: str, transport_type: str)  
  查询城市内交通方式（walk/taxi/metro）  
  示例：`env("goto('上海', '上海迪士尼度假区', '南兴园', '18:00', 'taxi')")`
---

示例：
用户输入：
"我们2人，从南京出发，到杭州旅行5天，要求如下：不希望游览中国动漫博物馆"

输出：
```json
{
  "DSL": [
    "people_number == 2",
    "start_city == '南京'",
    "target_city == '杭州'",
    "days == 5",
    "not(visit('中国动漫博物馆'))"
  ],
  "Functions": [
    "env(\"attractions_keys('杭州')\")",
    "env(\"attractions_select('杭州', 'type', lambda x: x != '中国动漫博物馆')\")",
    "env(\"accommodations_keys('杭州')\")",
    "env(\"accommodations_select('杭州', 'name', lambda x: True)\")",
    "env(\"restaurants_keys('杭州')\")",
    "env(\"restaurants_cuisine('杭州')\")",
    "env(\"restaurants_select('杭州', 'cuisine', lambda x: x == '<cuisine_type>')\")",
    "env(\"intercity_transport_select('南京', '杭州', 'train', '08:00')\")",
    "env(\"intercity_transport_select('杭州', '南京', 'train', '08:00')\")"
  ]
}
'''

        user_prompt = f"请将以下用户需求翻译成DSL约束条件和函数调用：{user_input}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        if self.llm is not None:
            response = self.llm._get_response(messages, one_line=False, json_mode=True)
            # print(f"[TPC_AGENT][DEBUG][Parser] LLM response: {response}")
            try:
                # 处理调试输出格式
                if response.startswith('[TPC_AGENT][DEBUG][LLM] response:'):
                    lines = response.split('\n')
                    response_content = '\n'.join(lines[1:])
                else:
                    response_content = response

                # 查找最后一个完整的JSON对象而不是第一个
                last_json_start = response_content.rfind('{')
                if last_json_start != -1:
                    # 从最后一个'{'开始向前搜索，找到完整的JSON对象
                    bracket_count = 0
                    in_string = False
                    escape_next = False
                    # 从后向前遍历
                    for i in range(len(response_content) - 1, last_json_start - 1, -1):
                        char = response_content[i]
                        if escape_next:
                            escape_next = False
                            continue
                        if char == '\\':
                            escape_next = True
                            continue
                        if char == '"' and not escape_next:
                            in_string = not in_string
                        if not in_string:
                            if char == '}':
                                bracket_count += 1
                            elif char == '{':
                                bracket_count -= 1
                                if bracket_count == 0:
                                    # 找到了完整的JSON对象
                                    json_str = response_content[i:last_json_start + 1]
                                    # 重新获取正确的子串
                                    json_str = response_content[i:]
                                    parsed = json.loads(json_str)
                                    # print(f"[TPC_AGENT][DEBUG][Parser] parsed: {parsed}")
                                    return parsed
                raise ValueError("No valid JSON object found")
            except Exception as e:
                print(f"[TPC_AGENT][DEBUG][Parser] 解析LLM response异常: {e}")
                parsed = {"DSL": [], "Functions": []}
            # print(f"[TPC_AGENT][DEBUG][Parser] parsed: {parsed}")
            return parsed
        else:
            # 本地模型，使用chat模板
            try:
                prompt = self.tokenizer.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True
                )
            except Exception:
                prompt = ""
                for msg in messages:
                    if msg["role"] == "system":
                        prompt += f"系统: {msg['content']}\n"
                    elif msg["role"] == "user":
                        prompt += f"用户: {msg['content']}\n"
                prompt += "助手: "

            inputs = self.tokenizer(prompt, return_tensors="pt")
            outputs = self.model.generate(
                **inputs,
                max_length=512,
                temperature=0.0,
                do_sample=False
            )
            result = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            # print(f"[TPC_AGENT][DEBUG][Parser] 本地模型 result: {result}")

            if result.startswith(prompt):
                result = result[len(prompt):]

            # 查找最后一个完整的JSON对象而不是第一个
            last_json_start = result.rfind('{')
            if last_json_start != -1:
                # 从最后一个'{'开始向前搜索，找到完整的JSON对象
                bracket_count = 0
                in_string = False
                escape_next = False
                # 从后向前遍历
                for i in range(len(result) - 1, last_json_start - 1, -1):
                    char = result[i]
                    if escape_next:
                        escape_next = False
                        continue
                    if char == '\\':
                        escape_next = True
                        continue
                    if char == '"' and not escape_next:
                        in_string = not in_string
                    if not in_string:
                        if char == '}':
                            bracket_count += 1
                        elif char == '{':
                            bracket_count -= 1
                            if bracket_count == 0:
                                # 找到了完整的JSON对象
                                json_str = result[i:last_json_start + 1]
                                # 重新获取正确的子串
                                json_str = result[i:]
                                parsed = json.loads(json_str)
                                # print(f"[TPC_AGENT][DEBUG][Parser] parsed: {parsed}")
                                return parsed

            # fallback返回默认值
            parsed = {"DSL": [], "Functions": []}
            # print(f"[TPC_AGENT][DEBUG][Parser] parsed: {parsed}")
            return parsed