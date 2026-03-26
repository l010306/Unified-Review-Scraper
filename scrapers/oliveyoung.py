"""
Olive Young 评论爬虫模块 - 基于 Selenium (支持 Shadow DOM)
"""
import time
import pandas as pd
import traceback
from typing import Optional, List, Dict, Any
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from tqdm import tqdm

from core.base_scraper import BaseScraper
from core.utils import clean_text

class OliveYoungScraper(BaseScraper):
    """Olive Young 评论爬虫类"""
    
    # Shadow DOM穿透JavaScript代码
    DEEP_CLICK_JS = """
        function deepClick(root, text) {
            const elements = root.querySelectorAll('span, button, a, div, li');
            for (let el of elements) {
                if (el.innerText && el.innerText.includes(text)) { 
                    el.click(); 
                    return true; 
                }
            }
            const hosts = root.querySelectorAll('*');
            for (let host of hosts) {
                if (host.shadowRoot && deepClick(host.shadowRoot, text)) {
                    return true;
                }
            }
            return false;
        }
        return deepClick(document, arguments[0]);
    """
    
    EXTRACT_REVIEWS_JS = """
        function getDeepData(node) {
            let data = { text: "", rating: "", date: "", info: "" };
            function walk(n) {
                if (n.nodeType === Node.TEXT_NODE) {
                    let t = n.textContent.trim();
                    if (t) data.text += t + " ";
                }
                if (n.childNodes) {
                    for (let child of n.childNodes) walk(child);
                }
                if (n.shadowRoot) {
                    for (let child of n.shadowRoot.childNodes) walk(child);
                }
            }
            let ratingEl = node.querySelector('[class*="rating"], [class*="score"], .point, .score, span[class*="point"]');
            if (ratingEl) data.rating = ratingEl.innerText || ratingEl.getAttribute('aria-label') || "";
            let dateEl = node.querySelector('[class*="date"], .date, span[class*="date"]');
            if (dateEl) data.date = dateEl.innerText || "";
            walk(node);
            return data;
        }
        function findAllItems(root, res) {
            const items = root.querySelectorAll('oy-review-review-item, .review-item');
            for (let item of items) { res.push(getDeepData(item)); }
            const hosts = root.querySelectorAll('*');
            for (let host of hosts) {
                if (host.shadowRoot) findAllItems(host.shadowRoot, res);
            }
        }
        let res = [];
        findAllItems(document, res);
        return res;
    """
    
    def __init__(self, output_name: Optional[str] = None):
        super().__init__(name="oliveyoung", output_name=output_name)
        self.driver = None
        self.wait = None
        self.collected_texts = set()
        
    def _init_driver(self):
        """初始化Chrome浏览器驱动"""
        self.logger.info("正在初始化Chrome浏览器...")
        chrome_options = Options()
        chrome_options.add_argument(f'--window-size={self.config.common.WINDOW_SIZE[0]},{self.config.common.WINDOW_SIZE[1]}')
        if self.config.common.HEADLESS:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument(f'user-agent={self.config.common.USER_AGENTS[0]}')
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.wait = WebDriverWait(self.driver, self.config.oliveyoung.PAGE_LOAD_WAIT)
        self.logger.info("✓ 浏览器初始化成功")
    
    def _click_element_with_retry(self, text, retries=3):
        """带重试机制的深度点击"""
        for i in range(retries):
            try:
                result = self.driver.execute_script(self.DEEP_CLICK_JS, text)
                if result:
                    self.logger.info(f"✓ 成功点击: {text}")
                    return True
                time.sleep(1)
            except:
                pass
        return False
    
    def _switch_to_review_tab(self):
        """切换到评论标签"""
        self.logger.info("正在切换到评论标签...")
        # 1. XPath
        try:
            tab_text = self.config.oliveyoung.SELECTORS['review_tab']
            xpath = f"//button[contains(text(), '{tab_text}')] | //span[contains(text(), '{tab_text}')]"
            elements = self.driver.find_elements(By.XPATH, xpath)
            for el in elements:
                try:
                    el.click()
                    self.logger.info(f"✓ 通过XPath成功点击: {tab_text}")
                    time.sleep(self.config.oliveyoung.TAB_SWITCH_WAIT)
                    return True
                except: continue
        except: pass

        # 2. Shadow DOM Click
        if self._click_element_with_retry(self.config.oliveyoung.SELECTORS['review_tab']):
            time.sleep(self.config.oliveyoung.TAB_SWITCH_WAIT)
            return True
        return False
    
    def _apply_sorting(self):
        """根据配置应用排序模式"""
        mode = self.config.oliveyoung.SORT_MODE
        if mode == 'default':
            return self._click_element_with_retry(self.config.oliveyoung.SELECTORS['default_sort'])
        elif mode == 'low_score':
            return self._click_element_with_retry(self.config.oliveyoung.SELECTORS['low_score_sort'])
        return True

    def _clean_olive_text(self, text):
        """Olive Young 特定清洗逻辑"""
        if not text: return ""
        t = clean_text(text)
        for key, marker in self.config.oliveyoung.CLEANING_RULES.items():
            if marker and marker in t:
                if key == 'option_marker':
                    parts = t.split(marker)
                    if len(parts) > 1: t = parts[1]
                else:
                    t = t.split(marker)[0]
        return t.strip()

    def _validate_review(self, text):
        """验证评论质量"""
        if not text or len(text) < self.config.oliveyoung.MIN_REVIEW_LENGTH: return False
        # 韩文检测
        if not any('\uac00' <= char <= '\ud7a3' for char in text): return False
        return True

    def scrape(self, url: str, target_count: int) -> pd.DataFrame:
        """主抓取流程"""
        results_data = []
        try:
            self._init_driver()
            self.logger.info("正在加载页面...")
            self.driver.get(url)
            self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            time.sleep(5)
            
            if not self._switch_to_review_tab():
                self.logger.error("无法切换到评论标签")
                return None
                
            self._apply_sorting()
            time.sleep(self.config.oliveyoung.SORT_WAIT)
            
            empty_scroll_count = 0
            pbar = tqdm(total=target_count, desc=f"{self.name} 进度", unit="条")
            
            while len(results_data) < target_count:
                items = self.driver.execute_script(self.EXTRACT_REVIEWS_JS)
                new_found = 0
                if items:
                    for item in items:
                        raw_text = item.get('text', '')
                        clean_t = self._clean_olive_text(raw_text)
                        
                        if self._validate_review(clean_t) and clean_t not in self.collected_texts:
                            self.collected_texts.add(clean_t)
                            results_data.append({
                                "Review": clean_t,
                                "Rating": item.get('rating', '').strip(),
                                "Date": item.get('date', '').strip()
                            })
                            new_found += 1
                            pbar.update(1)
                            if len(results_data) >= target_count: break
                
                if new_found > 0:
                    empty_scroll_count = 0
                else:
                    empty_scroll_count += 1
                    if empty_scroll_count >= self.config.oliveyoung.MAX_EMPTY_SCROLLS:
                        self.logger.info("已达到底部或无法加载更多")
                        break
                
                # 滚动
                self.driver.execute_script(f"window.scrollBy(0, {self.config.oliveyoung.SCROLL_DISTANCE});")
                time.sleep(self.config.oliveyoung.SCROLL_WAIT)
            
            pbar.close()
            return pd.DataFrame(results_data) if results_data else None

        finally:
            if self.driver:
                self.driver.quit()
                self.logger.info("✓ 浏览器已关闭")
