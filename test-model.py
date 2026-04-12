from transformers import AutoTokenizer, AutoModelForCausalLM

model_path = "/root/tpc_project/local_llm/Qwen3-4B"

def main():
    # 加载分词器和模型
    tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(model_path, trust_remote_code=True)

    # 测试输入文本
    input_text = "请帮我规划一条北京三日游的旅行路线。"

    # 编码输入
    inputs = tokenizer(input_text, return_tensors="pt")

    # 生成输出
    outputs = model.generate(**inputs, max_length=100)

    # 解码输出
    result = tokenizer.decode(outputs[0], skip_special_tokens=True)
    print("生成结果：", result)

if __name__ == "__main__":
    main()
