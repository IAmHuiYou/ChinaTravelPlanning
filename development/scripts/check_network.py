"""
网络和环境检查脚本
"""
import requests
import os
import subprocess

def check_network():
    print("=== 网络连接检查 ===")
    
    # 测试基本网络
    try:
        response = requests.get("https://www.baidu.com", timeout=10)
        print("✓ 基本网络连接正常")
    except:
        print("✗ 基本网络连接失败")
        return False
    
    # 测试HuggingFace连接
    try:
        response = requests.get("https://huggingface.co", timeout=10)
        print("✓ HuggingFace连接正常")
    except:
        print("✗ HuggingFace连接失败，建议使用镜像源")
    
    # 测试镜像源连接
    try:
        response = requests.get("https://hf-mirror.com", timeout=10)
        print("✓ HF镜像源连接正常")
    except:
        print("✗ HF镜像源连接失败")
    
    # 检查环境变量
    print("\n=== 环境变量检查 ===")
    hf_endpoint = os.environ.get('HF_ENDPOINT')
    if hf_endpoint:
        print(f"✓ HF_ENDPOINT已设置: {hf_endpoint}")
    else:
        print("✗ HF_ENDPOINT未设置")
    
    # 检查磁盘空间
    print("\n=== 磁盘空间检查 ===")
    result = subprocess.run(['df', '-h', '/'], capture_output=True, text=True)
    print(result.stdout)
    
    return True

if __name__ == "__main__":
    check_network()
