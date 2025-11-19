import argparse

import numpy as np

import sys
import os
import json

project_root_path = os.path.dirname(os.path.abspath(__file__))
if project_root_path not in sys.path: sys.path.insert(0, project_root_path)


from chinatravel.data.load_datasets import load_query
from chinatravel.evaluation.utils import load_json_file, validate_json

from chinatravel.evaluation.schema_constraint import evaluate_schema_constraints
from chinatravel.evaluation.commonsense_constraint import evaluate_commonsense_constraints
from chinatravel.evaluation.hard_constraint import evaluate_hard_constraints, evaluate_hard_constraints_v2
from chinatravel.evaluation.preference import evaluate_preference, evaluate_preference_v2


DEFAULT_ATTRACTION_PR="""
attraction_count = 0
for activity in allactivities(plan):
    if activity_type(activity) == 'attraction':
        attraction_count += 1
result=attraction_count/(4*day_count(plan))
"""


DEFAULT_TRANS_PR="""
time_cost = 0
transport_count = 0
for activity in allactivities(plan):
    transports = activity_transports(activity)
    if transports!=[]:
        transport_count += 1  
        time_cost += innercity_transport_time(transports)
average_time_cost = time_cost / transport_count if transport_count > 0 else -1
result= (-1/105) * average_time_cost + 8/7
"""
DEFAULT_RES_PR="""
res_count=0
for activity in allactivities(plan):
    if activity_type(activity) in ['breakfast', 'lunch', 'dinner']:
        res_count+=1
res_count=res_count/(day_count(plan))
result=res_count/3
"""
DEFAULT_PR=[
    DEFAULT_ATTRACTION_PR, 
    DEFAULT_TRANS_PR,
    DEFAULT_RES_PR
]

METHOD_LIST = [
]

from tqdm import tqdm
from chinatravel.symbol_verification.concept_func import func_dict
from copy import deepcopy

def cal_default_pr_score(query_index, query_data, result_data,all_pass_id):
    all_score=[]
    def clamp(value):
        return max(0.0, min(1.0, value))

    for ii, idx in enumerate(tqdm(query_index)):
        symbolic_input, plan = query_data[idx], result_data[idx]  
        results = []
        if idx not in all_pass_id:
            print(f"查询 {idx} 未通过所有约束检查 (总数: {len(all_pass_id)})，跳过偏好评分")
            print(f"通过检查的ID示例: {list(all_pass_id)[:10]}")
            results=np.zeros(len(DEFAULT_PR))
            all_score.append(np.array(results))
            continue
        print(f"正在处理查询 {idx} 的偏好评分")
        for i, constraint in enumerate(DEFAULT_PR):
            vars_dict = deepcopy(func_dict)
            vars_dict["plan"] = plan
            
            try:
                # Evaluate the constraint in a safe manner
                exec(
                    constraint,
                    {
                        "__builtins__": {
                            "set": set,
                        }
                    },
                    vars_dict,
                )
                res_i = vars_dict.get("result", False)
                print(f"约束 {i} 结果: {res_i}")
                # print("result: ", res_i)
                # print(type(res_i))
                results.append(clamp(res_i))
            except Exception as e:
                print(f"评估约束 {i} 时出错: {e}")
                results.append(0.)
        all_score.append(np.array(results))
    if len(all_score)==0:
        return np.zeros(len(DEFAULT_PR))
    print("平均偏好评分:", np.mean(all_score,axis=0))
    return np.mean(all_score,axis=0)



def load_result(args, query_index,path, verbose=True):

    def load_result_for_method(path):
        plans = {}
        for query_id in query_index:
            result_file = os.path.join(
                path, "{}.json".format(query_id)
            )

            try:
                if os.path.exists(result_file):
                    result = load_json_file(result_file)
                    plans[query_id] = result
                    print(f"已加载查询 {query_id} 的结果")
                    # 检查加载的数据结构
                    if result:
                        print(f"  结果键: {list(result.keys()) if isinstance(result, dict) else '不是字典'}")
                else:
                    print(f"结果文件不存在: {result_file}")
                    plans[query_id] = {}
            except Exception as e:
                print(f"加载结果文件 {result_file} 时出错: {e}")
                plans[query_id] = {}
        return plans

    result = {}

    result['default'] = load_result_for_method(path)

    if verbose:
        print(result)

    return ['default'], result

def write_file(file, content):
    """ Write content in file.
    """
    with open(file, 'a', encoding="utf-8") as f:
        f.write(content)
        
        
if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--splits", "-s", type=str, default="example")
    parser.add_argument(
        "--method", "-m", type=str, default="travel_agent"
    )  # , choices=METHOD_LIST)
    parser.add_argument("--preference", "-p", action="store_true", default=False)
    args = parser.parse_args()

    # print(args.splits)
    

    query_index, query_data = load_query(args)
    print(f"已加载 {len(query_index)} 个查询: {query_index[:5]}...")

    results_dir = os.path.join("results", args.method)
    print(f"正在从以下位置加载结果: {results_dir}")
    method_list, result_data = load_result(args, query_index, results_dir)
    
    # 显示加载的数据样本用于调试
    print("数据加载完成，显示前2个查询样本:")
    for i, idx in enumerate(query_index[:2]):
        print(f"  查询 {idx}: {query_data[idx]}")
        if idx in result_data['default']:
            print(f"  结果 {idx}: {result_data['default'][idx]}")
        else:
            print(f"  结果 {idx}: 未找到")
    print("")

    schema_file_path = 'chinatravel/evaluation/output_schema.json'
    schema = load_json_file(schema_file_path)


    scores = {}
    for method in method_list:




        print("方法: {}".format(args.method))

        if not os.path.exists("eval_res/splits_{}/{}/".format(args.splits, method)):
            os.makedirs("eval_res/splits_{}/{}/".format(args.splits, method))

        print("正在评估模式约束...")
        schema_rate, schema_result_agg, schema_pass_id = evaluate_schema_constraints(
            query_index, result_data[method], schema=schema
        )
        print("模式通过率:", schema_rate)
        print("模式通过数量:", len(schema_pass_id))
        print("模式通过的ID (前10个):", schema_pass_id[:10] if schema_pass_id else [])
        
        # 显示一些失败案例的详细信息
        if schema_result_agg is not None and len(schema_result_agg) > 0:
            failed_samples = schema_result_agg[schema_result_agg['schema'] == 0]
            print(f"模式验证失败样本数: {len(failed_samples)}")
            for idx in failed_samples['data_id'].head(3):
                print(f"  失败样本 {idx}: {result_data[method].get(idx, '未找到')}")
                # 验证单个样本
                plan_json = result_data[method].get(idx, {})
                if plan_json:
                    from jsonschema import validate
                    try:
                        validate(instance=plan_json, schema=schema)
                        print(f"  样本 {idx} 实际上通过了验证")
                    except Exception as e:
                        print(f"  样本 {idx} 验证错误: {str(e)[:200]}...")
        else:
            print("模式验证结果为空或无效")

        print("正在评估常识约束...")
        macro_comm, micro_comm, common_result_agg, commonsense_pass_id = evaluate_commonsense_constraints(
            query_index, query_data, result_data[method], verbose=True
        )

        print("常识约束:")
        print("微观通过率 {}".format(micro_comm))
        scores['MicEPR'] = micro_comm
        print("宏观通过率: {}".format(macro_comm))
        scores['MacEPR'] = macro_comm
        
        # 显示常识约束的详细结果
        if common_result_agg is not None:
            print(f"常识约束详情 (显示前3个):")
            print(common_result_agg.head(3))
            completely_passed = common_result_agg[(common_result_agg.iloc[:, 1:] == 0).all(axis=1)]
            print(f"完全通过常识约束: {len(completely_passed)}")
            
            # 显示失败的样本详情
            failed_samples = common_result_agg[(common_result_agg.iloc[:, 1:] != 0).any(axis=1)]
            print(f"常识约束失败样本数: {len(failed_samples)}")
            for idx in failed_samples['data_id'].head(5):  # 显示前5个失败样本
                print(f"  失败样本 {idx} 的详细信息:")
                # 重新运行带有详细输出的评估以获取错误信息
                from chinatravel.evaluation.commonsense_constraint import evaluate_commonsense_constraints as eval_commonsense
                try:
                    # 获取单个样本的详细错误信息
                    single_query_data = {idx: query_data[idx]}
                    single_result_data = {idx: result_data[method][idx]}
                    eval_commonsense([idx], single_query_data, single_result_data, verbose=True)
                except Exception as e:
                    print(f"    获取详细错误信息时出错: {e}")

        print("正在评估逻辑约束...")
        macro_logi, micro_logi, conditional_macro_logi, conditional_micro_logi, logi_result_agg, logi_pass_id = evaluate_hard_constraints_v2(
            query_index, query_data, result_data[method], env_pass_id=commonsense_pass_id, verbose=True
        )


    

        print("条件逻辑通过率: {}".format(conditional_micro_logi))
        scores['C-LPR'] = conditional_micro_logi

        # record the index of the queries that pass the logical constraints
        logical_pass_info = logi_result_agg.iloc[:, 1:]
        id_list = logi_result_agg.iloc[:, 0].tolist()

        all_pass_id = list(set(schema_pass_id) & set(commonsense_pass_id) & set(logi_pass_id))
        
        print("模式通过数量:", len(schema_pass_id))
        print("常识通过数量:", len(commonsense_pass_id))
        print("逻辑通过数量:", len(logi_pass_id))
        print("全部通过数量:", len(all_pass_id))
        print("全部通过的ID (前10个):", all_pass_id[:10])

        print("过滤通过率: ", 1. * len(all_pass_id) / len(query_index) * 100)
        fpr= 1. * len(all_pass_id) / len(query_index) * 100
        scores['FPR'] = fpr
        
        print("正在计算偏好评分...")
        pre_res=cal_default_pr_score(query_index,query_data,result_data[method],all_pass_id)
        scores['DAV']=pre_res[0]*100
        scores['ATT']=pre_res[1]*100
        scores['DDR']=pre_res[2]*100
        
        print("偏好评分 - DAV:", scores['DAV'], "ATT:", scores['ATT'], "DDR:", scores['DDR'])
        
        final_score=0.1*micro_comm+0.1*micro_comm+0.25*conditional_micro_logi+0.05*scores['DAV']+0.05*scores['ATT']+0.05*scores['DDR']+0.4*fpr
        print('总分: ',final_score)
        scores['overall'] = final_score
        print("详细评分:", scores)

        score_file = os.path.join('your_tpc_scores.json')    
        write_file(score_file, json.dumps(scores))
        if args.preference:
            print("偏好:")
            result_agg = evaluate_preference_v2(
                query_index,
                query_data,
                result_data[method],
                list(set(commonsense_pass_id) & set(logi_pass_id)),
                verbose=True
            )