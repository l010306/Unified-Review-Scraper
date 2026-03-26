import random
import time
import pandas as pd
from pathlib import Path
from typing import Tuple, List, Optional

def get_random_wait(wait_range: Tuple[float, float]) -> float:
    """获取随机等待时间（毫秒转秒）"""
    if isinstance(wait_range, (tuple, list)):
        return random.randint(wait_range[0], wait_range[1]) / 1000.0
    return wait_range / 1000.0

def clean_text(text: str) -> str:
    """清理字符串基础逻辑"""
    if not text:
        return ""
    return text.strip().replace('\n', ' ').replace('\r', '')

def parse_taobao_meta(meta_str: str) -> Tuple[str, str]:
    """
    解析淘宝元数据（日期和SKU）
    示例: "2026年1月3日\n已购：白色 128GB"
    """
    date = ""
    sku = ""
    if not meta_str:
        return date, sku
    
    parts = meta_str.split('\n')
    date = parts[0].strip()
    if len(parts) > 1:
        sku = parts[1].replace('已购：', '').strip()
    
    return date, sku

def export_to_excel(df: pd.DataFrame, file_path: Path) -> bool:
    """
    带错误处理的Excel导出
    """
    try:
        df.to_excel(file_path, index=False, engine='openpyxl')
        return True
    except Exception as e:
        print(f"❌ Excel导出失败: {e}")
        return False

def ensure_path(path: Path):
    """确保路径所在的父目录存在"""
    path.mkdir(parents=True, exist_ok=True)
