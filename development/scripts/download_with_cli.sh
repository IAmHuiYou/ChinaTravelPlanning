#!/bin/bash

# 激活环境
source ~/python310_env/bin/activate

# 设置镜像源
export HF_ENDPOINT=https://hf-mirror.com

# 安装huggingface-hub cli工具
pip install --upgrade huggingface_hub

# 创建模型目录
mkdir -p /root/tpc_project/models

# 使用CLI下载模型
echo "使用huggingface-cli下载模型..."
huggingface-cli download Qwen/Qwen2.5-7B-Instruct \
    --cache-dir /root/tpc_project/models \
    --resume-download

echo "下载完成！"
