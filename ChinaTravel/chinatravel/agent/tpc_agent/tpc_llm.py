import os
import sys
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

project_root_path = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if project_root_path not in sys.path:
    sys.path.append(project_root_path)
if os.path.dirname(project_root_path) not in sys.path:
    sys.path.append(os.path.dirname(project_root_path))

from agent.llms import AbstractLLM

class TPCLLM(AbstractLLM):
    def __init__(self, model_path=None):
        super().__init__()
        self.name = "TPCLLM"
        # 默认模型路径，可根据实际情况修改
        if model_path is None:
            model_path = os.path.join(os.path.dirname(__file__), "local_llm", "Qwen3-4B")
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True, local_files_only=True)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            trust_remote_code=True,
            torch_dtype=torch.float16,
            device_map="auto",
            low_cpu_mem_usage=True,
            local_files_only=True
        )
        self.model.eval()
        if torch.cuda.is_available():
            self.model.to("cuda")
        else:
            self.model.to("cpu")

    def _get_response(self, messages, one_line=False, json_mode=False, max_tokens=512, temperature=0.7):
        # 使用tokenizer的chat模板来正确处理多轮对话
        try:
            # 尝试使用apply_chat_template方法处理消息
            prompt = self.tokenizer.apply_chat_template(
                messages, 
                tokenize=False, 
                add_generation_prompt=True
            )
        except Exception:
            # 如果无法使用chat模板，则手动拼接对话
            prompt = ""
            for msg in messages:
                if msg["role"] == "system":
                    prompt += f"系统: {msg['content']}\n"
                elif msg["role"] == "user":
                    prompt += f"用户: {msg['content']}\n"
                elif msg["role"] == "assistant":
                    prompt += f"助手: {msg['content']}\n"
            
            if not any(msg["role"] == "assistant" for msg in messages):
                prompt += "助手: "

        if json_mode:
            prompt += "\n请只输出JSON格式结果。请不要重复系统提示或用户输入。"

        #print(f"[TPC_AGENT][DEBUG][LLM] messages: {messages}")
        # print(f"[TPC_AGENT][DEBUG][LLM] prompt: {prompt}")
        inputs = self.tokenizer(prompt, return_tensors="pt")
        if torch.cuda.is_available():
            inputs = {k: v.to("cuda") for k, v in inputs.items()}
        
        # 处理temperature参数，当temperature为0.0时使用贪婪解码
        do_sample = temperature > 0.0
        if temperature == 0.0:
            temperature = 1.0  # 虽然不会被使用，但避免错误
            
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                temperature=temperature,
                do_sample=do_sample,
                pad_token_id=self.tokenizer.eos_token_id
            )
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        #print(f"[TPC_AGENT][DEBUG][LLM] response: {response}")
        
        # 只保留模型新生成部分，去除提示部分
        if response.startswith(prompt):
            response = response[len(prompt):]
        
        # 只保留模型新生成部分
        if one_line:
            response = response.split("\n")[0]
        if json_mode:
            # 尝试提取JSON
            json_start = response.find('{')
            if json_start != -1:
                response = response[json_start:]
        return response