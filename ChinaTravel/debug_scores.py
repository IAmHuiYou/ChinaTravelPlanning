import json
import os

# 简化版评分诊断脚本
def debug_scores():
    # 检查是否存在结果文件
    results_dir = os.path.join("results", "TPCAgent_TPCLLM")
    print(f"检查结果目录: {results_dir}")
    
    if not os.path.exists(results_dir):
        print("结果目录不存在")
        return
    
    # 列出一些结果文件
    result_files = [f for f in os.listdir(results_dir) if f.endswith('.json')]
    print(f"找到 {len(result_files)} 个结果文件")
    print("前几个结果文件:", result_files[:5])
    
    # 尝试加载一个结果文件
    if result_files:
        sample_file = os.path.join(results_dir, result_files[0])
        try:
            with open(sample_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"成功加载样本文件 {result_files[0]}")
            print("文件内容结构:")
            print(json.dumps(data, indent=2, ensure_ascii=False)[:500] + "...")
        except Exception as e:
            print(f"加载样本文件失败: {e}")
    
    # 检查评分文件
    score_file = 'your_tpc_scores.json'
    if os.path.exists(score_file):
        try:
            with open(score_file, 'r', encoding='utf-8') as f:
                scores = json.load(f)
            print("当前评分结果:")
            print(json.dumps(scores, indent=2, ensure_ascii=False))
        except Exception as e:
            print(f"加载评分文件失败: {e}")
    else:
        print("评分文件不存在")

if __name__ == "__main__":
    debug_scores()