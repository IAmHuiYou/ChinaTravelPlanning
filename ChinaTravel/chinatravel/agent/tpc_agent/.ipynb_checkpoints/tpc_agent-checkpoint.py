import sys
import os
import time
import argparse
import json
from .tpc_llm import TPCLLM
from ..base import AbstractAgent, BaseAgent
from .parser import Parser
from .planner import Planner
from .formatter import Formatter
from ...environment.world_env import WorldEnv

class TPCAgent(BaseAgent):
    def __init__(self, **kwargs):
        super().__init__(name="TPC", **kwargs)
        self.llm = TPCLLM()
        self.parser = Parser(llm=self.llm)
        self.planner = Planner(llm=self.llm)
        self.formatter = Formatter(llm=self.llm)
        self.env = WorldEnv()

    def run(self, query, prob_idx, oralce_translation=False):
        print(f"[TPC_AGENT][DEBUG] 输入query: {query}")
        print(f"[TPC_AGENT][DEBUG] prob_idx: {prob_idx}, oralce_translation: {oralce_translation}")
        self.reset_clock()
        # 1. 解析用户输入
        parse_result = self.parser.parse(query)
        print(f"[TPC_AGENT][DEBUG] parser输出: {parse_result}")

        dsl = parse_result.get("DSL", "")
        functions = parse_result.get("Functions", [])

        print(f"[TPC_AGENT][DEBUG] dsl: {dsl}")
        print(f"[TPC_AGENT][DEBUG] functions: {functions}")

        # 2. API调用
        api_results = []
        for func in functions:
            try:
                cmd = func["cmd"] if isinstance(func, dict) else str(func)
                # 去除cmd字符串中的env()包装
                if cmd.startswith('env("') and cmd.endswith('")'):
                    cmd = cmd[5:-2]
                print(f"[TPC_AGENT][DEBUG] 执行API cmd: {cmd}")
                result = self.env(cmd)
                print(f"[TPC_AGENT][DEBUG] API结果: {result}")

                api_results.append({"cmd": cmd, "result": str(result)})
            except Exception as e:
                print(f"[TPC_AGENT][DEBUG] API调用异常: {e}")
                api_results.append({"cmd": cmd, "result": str(e)})
        print(f"[TPC_AGENT][DEBUG] api_results: {api_results}")

        # 3. 规划器生成方案
        plan = self.planner.plan(api_results, parse_result)
        print(f"[TPC_AGENT][DEBUG] planner输出: {plan}")

#         # 4. 格式化器规范化输出
#         formatted_plan = self.formatter.format(plan, api_results)
#         print(f"[TPC_AGENT][DEBUG] formatter输出: {formatted_plan}")

#         result = {
#             "itinerary": formatted_plan,
#             "elapsed_time(sec)": time.time() - self.start_clock,
#         }
#         print(f"[TPC_AGENT][DEBUG] 最终输出: {result}")
#         return True, result
        return plan