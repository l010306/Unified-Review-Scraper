"""
统一配置文件 - 集中管理所有站点的配置参数
"""
import os
from pathlib import Path
from typing import Dict, Any

class BaseConfig:
    """通用基础配置"""
    BASE_DIR = Path(__file__).resolve().parent.parent
    OUTPUT_DIR = BASE_DIR / "data"
    LOG_DIR = BASE_DIR / "logs"
    
    # 浏览器通用配置
    HEADLESS = False
    WINDOW_SIZE = (1920, 1080)
    USER_AGENTS = [
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ]
    
    # 日志通用配置
    LOG_LEVEL = "INFO"
    LOG_TO_FILE = True
    LOG_TO_CONSOLE = True

    @classmethod
    def ensure_dirs(cls):
        """确保必要的目录存在"""
        cls.OUTPUT_DIR.mkdir(exist_ok=True)
        if cls.LOG_TO_FILE:
            cls.LOG_DIR.mkdir(exist_ok=True)

class TaobaoConfig(BaseConfig):
    """淘宝/天猫特定配置"""
    AUTH_FILE = BaseConfig.BASE_DIR / "auth.json"
    BROWSER_TYPE = "chromium"
    DEFAULT_TARGET_URL = "https://item.taobao.com/item.htm?id=595843522639"
    
    # 等待时间（毫秒）
    LOGIN_TIMEOUT = 60000
    PAGE_LOAD_WAIT = 3000
    SCROLL_WAIT = (2000, 5000)
    CLICK_WAIT = (800, 1500)
    
    SCROLL_DISTANCE = 1200
    MAX_RETRIES = 8
    DEFAULT_TARGET_COUNT = 100
    ENABLE_EXCEL_EXPORT = True
    
    SELECTORS = {
        # 评价标签及全量按钮
        "review_tab": 'div[class*="tabDetailItemTitle--"], .rc-tabs-tab-btn',
        "show_all_button": 'div[class*="ShowButton--"], .show-all-btn',
        
        # 评论项及其子元素
        "comment_card": 'div[class*="Comment--"]',
        "user_name": '[class*="userName--"]',
        "meta_info": '[class*="meta--"], [class*="commentMeta--"]',
        "rating": '[class*="rating--"]',
        "content": '[class*="content--"], [class*="commentContent--"]',
        "images": '[class*="imageWrapper--"] img, .comment-image img',
        
        # 追评相关
        "append_box": 'div[class*="append--"]',
        "append_content": '[class*="content--"]',
        "append_images": '[class*="imageWrapper--"] img',
        
        # 折叠/加载更多
        "fold_button": 'div[class*="foldInfoContent--"]',
    }

class OliveYoungConfig(BaseConfig):
    """Olive Young 特定配置"""
    DEFAULT_TARGET_URL = 'https://www.oliveyoung.co.kr/store/goods/getGoodsDetail.do?goodsNo=A000000238634'
    DEFAULT_TARGET_COUNT = 20
    SORT_MODE = 'low_score' # 'default', 'low_score'
    
    # 等待时间（秒）
    PAGE_LOAD_WAIT = 10
    TAB_SWITCH_WAIT = 5
    SORT_WAIT = 3
    SCROLL_WAIT = 3.5
    
    SCROLL_DISTANCE = 1200
    MAX_EMPTY_SCROLLS = 3
    
    MIN_REVIEW_LENGTH = 5
    MAX_REVIEW_LENGTH = 5000
    
    SELECTORS = {
        'review_tab': '리뷰&셔터',
        'review_tab_selector': 'button[class*="GoodsDetailTabs_tab-item"]',
        'default_sort': '추천순',
        'low_score_sort': '평점 낮은순',
        'review_item': 'oy-review-review-item, .review-item'
    }
    
    CLEANING_RULES = {
        'option_marker': '[옵션]',
        'report_button': '신고하기',
        'helpful_marker': '도움됨',
    }

class Config:
    """组合配置类"""
    common = BaseConfig
    taobao = TaobaoConfig
    oliveyoung = OliveYoungConfig
    
    @staticmethod
    def ensure_dirs():
        BaseConfig.ensure_dirs()
