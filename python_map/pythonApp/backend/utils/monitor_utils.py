#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
监控工具模块 - 记录模型性能指标
"""

import os
import time
import csv
import logging
import json
from datetime import datetime
from pathlib import Path

# 配置日志
logger = logging.getLogger(__name__)

# 配置日志目录
LOG_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / "logs"
PERFORMANCE_FILE = LOG_DIR / "model_performance.csv"

def ensure_log_dir():
    """确保日志目录存在"""
    if not LOG_DIR.exists():
        LOG_DIR.mkdir(parents=True)
    
    if not PERFORMANCE_FILE.exists():
        with open(PERFORMANCE_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Timestamp', 'Model', 'ResponseTime_ms', 'Status', 'ErrorMessage'])

def record_performance(model_name, start_time, status='success', error_msg=''):
    """
    记录模型性能
    
    Args:
        model_name (str): 模型名称
        start_time (float): 开始时间戳
        status (str): 状态 'success' 或 'failure'
        error_msg (str): 错误信息
    """
    try:
        ensure_log_dir()
        
        end_time = time.time()
        duration_ms = round((end_time - start_time) * 1000, 2)
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        with open(PERFORMANCE_FILE, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, model_name, duration_ms, status, error_msg])
            
        logger.info(f"Performance recorded: {model_name} took {duration_ms}ms, status: {status}")
        
    except Exception as e:
        logger.error(f"Error recording performance: {e}")

class ModelMonitor:
    """模型监控上下文管理器"""
    def __init__(self, model_name):
        self.model_name = model_name
        self.start_time = None
        
    def __enter__(self):
        self.start_time = time.time()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        status = 'success'
        error_msg = ''
        
        if exc_type:
            status = 'failure'
            error_msg = str(exc_val)
            
        record_performance(self.model_name, self.start_time, status, error_msg)

def get_model_stats():
    """
    获取模型性能统计数据
    
    Returns:
        dict: 模型统计数据 {model_name: {total, success, failure, avg_time, success_rate}}
    """
    stats = {}
    
    if not PERFORMANCE_FILE.exists():
        return stats
        
    try:
        with open(PERFORMANCE_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                model = row['Model']
                status = row['Status']
                try:
                    duration = float(row['ResponseTime_ms'])
                except ValueError:
                    duration = 0.0
                
                if model not in stats:
                    stats[model] = {
                        'total': 0,
                        'success': 0,
                        'failure': 0,
                        'total_time': 0.0
                    }
                
                stats[model]['total'] += 1
                if status == 'success':
                    stats[model]['success'] += 1
                    stats[model]['total_time'] += duration
                else:
                    stats[model]['failure'] += 1
        
        # 计算平均时间和成功率
        for model, data in stats.items():
            if data['success'] > 0:
                data['avg_time'] = round(data['total_time'] / data['success'], 2)
            else:
                data['avg_time'] = 0.0
            
            if data['total'] > 0:
                data['success_rate'] = round((data['success'] / data['total']) * 100, 2)
            else:
                data['success_rate'] = 0.0
                
            del data['total_time']  # 移除中间数据
            
    except Exception as e:
        logger.error(f"Error reading performance stats: {e}")
        
    return stats
