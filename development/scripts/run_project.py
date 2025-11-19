"""
项目运行脚本
"""
import os
import sys
import subprocess

def setup_environment():
    """设置环境变量和路径"""
    project_root = "/root/tpc_project"
    china_travel_path = os.path.join(project_root, "ChinaTravel")
    
    # 添加路径到Python path
    if china_travel_path not in sys.path:
        sys.path.insert(0, china_travel_path)
    
    # 设置工作目录
    os.chdir(china_travel_path)
    
    print(f"工作目录: {os.getcwd()}")
    print(f"Python路径已添加: {china_travel_path}")

def run_tpc_competition():
    """运行TPC比赛代码"""
    setup_environment()
    
    # 检查必要文件
    required_files = [
        "run_tpc.py",
        "chinatravel/agent/tpc_agent/tpc_llm.py"
    ]
    
    for file_path in required_files:
        if not os.path.exists(file_path):
            print(f"警告: 缺少文件 {file_path}")
    
    # 运行命令
    cmd = [
        "python", "run_tpc.py",
        "--splits", "tpc_aic_phase1",
        "--agent", "TPCAgent", 
        "--llm", "TPCLLM"
    ]
    
    print(f"运行命令: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        print("标准输出:")
        print(result.stdout)
        if result.stderr:
            print("错误输出:")
            print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"运行失败: {e}")
        return False

if __name__ == "__main__":
    run_tpc_competition()
