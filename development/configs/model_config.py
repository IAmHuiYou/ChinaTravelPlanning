"""
模型配置文件
"""

# 模型相关配置
MODEL_CONFIG = {
    "name": "Qwen/Qwen2.5-7B-Instruct",
    "cache_dir": "/root/tpc_project/models",
    "torch_dtype": "float16",
    "device_map": "auto",
    "trust_remote_code": True,
}

# 生成参数配置
GENERATION_CONFIG = {
    "max_new_tokens": 1024,
    "temperature": 0.7,
    "top_p": 0.8,
    "do_sample": True,
    "pad_token_id": None,  # 将在加载时设置
}

# 性能配置
PERFORMANCE_CONFIG = {
    "batch_size": 1,
    "max_input_length": 4096,
    "timeout_per_query": 300,  # 5分钟
}
