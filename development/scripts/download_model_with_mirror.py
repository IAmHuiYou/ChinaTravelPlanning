"""
使用镜像源下载模型脚本
"""
import os
import sys
sys.path.append('/root/tpc_project/development/configs')

from model_config import MODEL_CONFIG
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch

def download_model_with_mirror():
    model_name = MODEL_CONFIG["name"]
    cache_dir = MODEL_CONFIG["cache_dir"]
    
    print(f"开始下载模型: {model_name}")
    print(f"保存路径: {cache_dir}")
    
    # 设置镜像源环境变量
    os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
    
    # 确保目录存在
    os.makedirs(cache_dir, exist_ok=True)
    
    try:
        # 下载tokenizer
        print("下载tokenizer...")
        tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            cache_dir=cache_dir,
            trust_remote_code=MODEL_CONFIG["trust_remote_code"]
        )
        
        # 下载模型
        print("下载模型...")
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            cache_dir=cache_dir,
            torch_dtype=getattr(torch, MODEL_CONFIG["torch_dtype"]),
            trust_remote_code=MODEL_CONFIG["trust_remote_code"],
            low_cpu_mem_usage=True
        )
        
        print("模型下载完成！")
        
        # 简单测试
        print("测试模型...")
        test_input = "你好"
        inputs = tokenizer(test_input, return_tensors="pt")
        
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=20,
                temperature=0.7
            )
        
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        print(f"测试成功: {response}")
        
        return True
        
    except Exception as e:
        print(f"下载失败: {e}")
        return False

if __name__ == "__main__":
    success = download_model_with_mirror()
    if success:
        print("✓ 模型部署成功！")
    else:
        print("✗ 模型部署失败！")
