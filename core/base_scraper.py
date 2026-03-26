import time
import logging
import pandas as pd
from pathlib import Path
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from .config import Config
from .utils import ensure_path, export_to_excel

class BaseScraper(ABC):
    """
    爬虫基类 - 定义标准接口和通用组件
    """
    
    def __init__(self, name: str, output_name: Optional[str] = None):
        self.name = name
        self.output_name = output_name or f"{name}_reviews"
        self.config = Config
        self.results_df = None
        
        # 确保目录存在
        self.config.ensure_dirs()
        self._setup_logger()
        
    def _setup_logger(self):
        """配置标准日志"""
        self.logger = logging.getLogger(self.name)
        if not self.logger.handlers:
            self.logger.setLevel(getattr(logging, self.config.common.LOG_LEVEL))
            formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(name)s: %(message)s')
            
            if self.config.common.LOG_TO_CONSOLE:
                console_handler = logging.StreamHandler()
                console_handler.setFormatter(formatter)
                self.logger.addHandler(console_handler)
                
            if self.config.common.LOG_TO_FILE:
                log_file = self.config.common.LOG_DIR / f"{self.name}.log"
                file_handler = logging.FileHandler(log_file, encoding='utf-8')
                file_handler.setFormatter(formatter)
                self.logger.addHandler(file_handler)

    @abstractmethod
    def scrape(self, url: str, target_count: int) -> pd.DataFrame:
        """子类必须实现的抓取方法"""
        pass

    def run(self, url: str, target_count: int):
        """标准运行流程：抓取 -> 保存"""
        self.logger.info("=" * 60)
        self.logger.info(f"{self.name} 爬虫启动")
        self.logger.info(f"目标URL: {url}")
        self.logger.info(f"目标数量: {target_count}")
        self.logger.info("=" * 60)
        
        try:
            df = self.scrape(url, target_count)
            if df is not None and not df.empty:
                self.results_df = df
                self.save_data(df)
                self.logger.info(f"🎉 {self.name} 任务圆满完成！共抓取 {len(df)} 条数据。")
            else:
                self.logger.warning(f"❌ {self.name} 未抓取到任何有效数据。")
        except Exception as e:
            self.logger.error(f"❌ {self.name} 运行出错: {e}", exc_info=True)
            raise

    def save_data(self, df: pd.DataFrame):
        """标准数据保存逻辑"""
        if df is None or df.empty:
            return
            
        timestamp = int(time.time())
        base_path = self.config.common.OUTPUT_DIR / f"{self.output_name}_{timestamp}"
        
        # 1. 保存 CSV
        csv_path = base_path.with_suffix(".csv")
        df.to_csv(csv_path, index=False, encoding='utf-8-sig')
        self.logger.info(f"✓ CSV已保存: {csv_path}")
        
        # 2. 保存 JSON
        json_path = base_path.with_suffix(".json")
        df.to_json(json_path, orient='records', force_ascii=False, indent=2)
        self.logger.info(f"✓ JSON已保存: {json_path}")
        
        # 3. 保存 Excel (抽离出的工具函数)
        if getattr(self.config.taobao, 'ENABLE_EXCEL_EXPORT', True):
            excel_path = base_path.with_suffix(".xlsx")
            if export_to_excel(df, excel_path):
                self.logger.info(f"✓ Excel已保存: {excel_path}")
