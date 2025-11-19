"""
使用ModelScope下载模型（国内更快）
"""
import os
import sys

def download_from_modelscope():
    try:
        # 安装modelscope
        os.system("pip install modelscope")
        
        from modelscope import snapshot_download
        
        model_dir = snapshot_download(
            'qwen/Qwen2.5-7B-Instruct',
            cache_dir='/root/tpc_project/models'
        )
        
        print(f"模型下载到: {model_dir}")
        
        # 测试加载
        from transformers import AutoModelForCausalLM, AutoTokenizer
        import torch
        
        tokenizer = AutoTokenizer.from_pretrained(model_dir, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            model_dir,
            torch_dtype=torch.float16,
            trust_remote_code=True,
            low_cpu_mem_usage=True
        )
        
        print("模型加载测试成功！")
        return True
        
    except Exception as e:
        print(f"ModelScope下载失败: {e}")
        return False

if __name__ == "__main__":
    success = download_from_modelscope()
    if success:
        print("✓ ModelScope下载成功！")
    else:
        print("✗ ModelScope下载失败！")
