"""
环境测试脚本
"""
import torch
import transformers
import sys
import psutil
import os

def test_environment():
    print("=== 环境测试报告 ===")
    
    # Python版本
    print(f"Python版本: {sys.version}")
    
    # PyTorch信息
    print(f"PyTorch版本: {torch.__version__}")
    print(f"CUDA可用: {torch.cuda.is_available()}")
    
    if torch.cuda.is_available():
        print(f"CUDA版本: {torch.version.cuda}")
        print(f"GPU数量: {torch.cuda.device_count()}")
        for i in range(torch.cuda.device_count()):
            gpu_name = torch.cuda.get_device_name(i)
            gpu_memory = torch.cuda.get_device_properties(i).total_memory / 1024**3
            print(f"GPU {i}: {gpu_name} ({gpu_memory:.1f}GB)")
    
    # Transformers版本
    print(f"Transformers版本: {transformers.__version__}")
    
    # 系统资源
    memory = psutil.virtual_memory()
    print(f"系统内存: {memory.total / 1024**3:.1f}GB (可用: {memory.available / 1024**3:.1f}GB)")
    
    # 磁盘空间
    disk = psutil.disk_usage('/')
    print(f"磁盘空间: {disk.total / 1024**3:.1f}GB (可用: {disk.free / 1024**3:.1f}GB)")
    
    # 检查关键目录
    project_dirs = [
        "/root/tpc_project/ChinaTravel",
        "/root/tpc_project/models",
        "/root/tpc_project/logs"
    ]
    
    print("\n=== 目录检查 ===")
    for dir_path in project_dirs:
        exists = os.path.exists(dir_path)
        print(f"{dir_path}: {'✓' if exists else '✗'}")

if __name__ == "__main__":
    test_environment()
