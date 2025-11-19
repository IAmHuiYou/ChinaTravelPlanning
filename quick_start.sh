#!/bin/bash
# 快速启动脚本

# 激活环境
source ~/qwen_env/bin/activate

# 进入项目目录
cd ~/tpc_project

echo "环境已激活，项目目录: $(pwd)"
echo "可用命令:"
echo "  python development/scripts/test_environment.py  # 测试环境"
echo "  python development/scripts/download_model.py    # 下载模型"
echo "  python development/scripts/run_project.py       # 运行项目"
echo "  cd ChinaTravel && python run_tpc.py --splits tpc_aic_phase1 --agent TPCAgent --llm TPCLLM"
