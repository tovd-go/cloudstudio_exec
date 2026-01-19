#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
POC日志分析工具
用于分析和可视化安全研究POC的执行情况
"""

import json
import sys
from datetime import datetime
from collections import defaultdict

def load_logs(log_file):
    """加载JSONL格式的日志"""
    logs = []
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    logs.append(json.loads(line))
    except FileNotFoundError:
        print(f"错误: 找不到日志文件 {log_file}")
        sys.exit(1)
    return logs

def analyze_generations(logs):
    """分析每一代的统计信息"""
    generations = defaultdict(list)
    
    for log in logs:
        gen = log.get('generation', 0)
        generations[gen].append(log)
    
    return generations

def print_statistics(generations):
    """打印统计信息"""
    print("\n" + "="*80)
    print("📊 POC 执行统计")
    print("="*80)
    
    total_instances = sum(len(logs) for logs in generations.values())
    
    print(f"\n总日志条目: {total_instances}")
    print(f"传播代数: {len(generations)}")
    print(f"最大深度: {max(generations.keys()) if generations else 0}")
    
    print("\n每代统计:")
    print("-" * 80)
    print(f"{'代数':<10} {'实例数':<15} {'主机名示例':<30}")
    print("-" * 80)
    
    for gen in sorted(generations.keys()):
        logs = generations[gen]
        # 按poc_id去重计数
        unique_pocs = set(log.get('poc_id', 'unknown') for log in logs)
        unique_hostnames = set(log.get('hostname', 'unknown') for log in logs)
        
        hostnames_str = ', '.join(list(unique_hostnames)[:3])
        if len(unique_hostnames) > 3:
            hostnames_str += '...'
        
        print(f"第{gen}代{'':<6} {len(unique_pocs):<15} {hostnames_str:<30}")
    
    print("-" * 80)

def print_propagation_tree(generations):
    """打印传播树"""
    print("\n" + "="*80)
    print("🌳 传播树结构")
    print("="*80 + "\n")
    
    # 构建父子关系
    tree = defaultdict(list)
    all_pocs = {}
    
    for gen in generations.values():
        for log in gen:
            poc_id = log.get('poc_id', 'unknown')
            parent_id = log.get('parent_id', 'root')
            generation = log.get('generation', 0)
            hostname = log.get('hostname', 'unknown')
            
            if poc_id not in all_pocs:
                all_pocs[poc_id] = {
                    'generation': generation,
                    'parent': parent_id,
                    'hostname': hostname,
                    'first_seen': log.get('timestamp', '')
                }
                tree[parent_id].append(poc_id)
    
    # 递归打印树
    def print_node(poc_id, depth=0):
        if poc_id == 'root':
            print("🌱 ROOT")
            for child in tree.get(poc_id, []):
                print_node(child, depth + 1)
        else:
            info = all_pocs.get(poc_id, {})
            prefix = "    " * depth + "└── "
            
            gen = info.get('generation', '?')
            hostname = info.get('hostname', 'unknown')[:20]
            poc_short = poc_id[:16] + "..."
            
            print(f"{prefix}第{gen}代 [{poc_short}] @ {hostname}")
            
            for child in tree.get(poc_id, []):
                print_node(child, depth + 1)
    
    print_node('root')
    print()

def check_safety_violations(logs):
    """检查是否有违反安全限制的情况"""
    print("\n" + "="*80)
    print("🔍 安全检查")
    print("="*80 + "\n")
    
    violations = []
    max_depth = 0
    propagation_count = 0
    
    for log in logs:
        gen = log.get('generation', 0)
        if gen > max_depth:
            max_depth = gen
        
        if log.get('message', '').find('新应用已创建') >= 0:
            propagation_count += 1
    
    # 检查深度
    if max_depth > 2:
        violations.append(f"⚠️ 警告: 传播深度 {max_depth} 超过建议值 2")
    else:
        print(f"✅ 传播深度: {max_depth} (符合限制)")
    
    # 检查传播次数
    if propagation_count > 5:
        violations.append(f"⚠️ 警告: 传播次数 {propagation_count} 过多")
    else:
        print(f"✅ 传播次数: {propagation_count} (在合理范围内)")
    
    # 检查是否有紧急停止记录
    emergency_stops = [log for log in logs if '紧急停止' in log.get('message', '')]
    if emergency_stops:
        print(f"✅ 检测到 {len(emergency_stops)} 次紧急停止触发")
    
    if violations:
        print("\n" + "!"*80)
        for v in violations:
            print(v)
        print("!"*80)
    else:
        print("\n✅ 所有安全检查通过")
    
    print()

def print_timeline(logs):
    """打印时间线"""
    print("\n" + "="*80)
    print("⏱️ 执行时间线")
    print("="*80 + "\n")
    
    # 按时间排序
    sorted_logs = sorted(logs, key=lambda x: x.get('timestamp', ''))
    
    print(f"{'时间':<25} {'代数':<8} {'级别':<10} {'消息':<40}")
    print("-" * 80)
    
    for log in sorted_logs[:20]:  # 只显示前20条
        timestamp = log.get('timestamp', '')[:19]
        gen = f"第{log.get('generation', '?')}代"
        level = log.get('level', 'INFO')
        message = log.get('message', '')[:40]
        
        print(f"{timestamp:<25} {gen:<8} {level:<10} {message:<40}")
    
    if len(sorted_logs) > 20:
        print(f"\n... 还有 {len(sorted_logs) - 20} 条日志 ...")
    
    print()

def generate_report(log_file):
    """生成完整分析报告"""
    print("\n" + "🔬"*40)
    print("Cloud Studio 安全研究 POC - 日志分析报告")
    print("🔬"*40)
    print(f"\n日志文件: {log_file}")
    print(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 加载日志
    logs = load_logs(log_file)
    if not logs:
        print("\n⚠️ 日志文件为空或格式错误")
        return
    
    print(f"日志条目数: {len(logs)}")
    
    # 分析
    generations = analyze_generations(logs)
    
    # 打印各种统计
    print_statistics(generations)
    print_propagation_tree(generations)
    print_timeline(logs)
    check_safety_violations(logs)
    
    print("="*80)
    print("📝 分析完成")
    print("="*80 + "\n")

def main():
    if len(sys.argv) < 2:
        print("用法: python poc_analysis.py <日志文件>")
        print("\n示例:")
        print("  python poc_analysis.py poc_logs.jsonl")
        sys.exit(1)
    
    log_file = sys.argv[1]
    generate_report(log_file)

if __name__ == '__main__':
    main()
