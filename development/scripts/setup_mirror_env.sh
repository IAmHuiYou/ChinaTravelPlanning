#!/bin/bash

echo "设置Hugging Face镜像环境..."

# 设置镜像源
export HF_ENDPOINT=https://hf-mirror.com

# 将环境变量写入bashrc（永久生效）
echo 'export HF_ENDPOINT=https://hf-mirror.com' >> ~/.bashrc

# 激活Python环境
source ~/python310_env/bin/activate

echo "环境设置完成！"
echo "现在可以运行: python ~/tpc_project/development/scripts/download_model.py"
