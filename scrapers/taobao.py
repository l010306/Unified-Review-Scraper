"""
淘宝/天猫评价爬虫模块 - 基于 Playwright
"""
import time
import random
import pandas as pd
from typing import Optional, List, Dict, Any, Set
from tqdm import tqdm
from playwright.sync_api import sync_playwright

try:
    from playwright_stealth import stealth_sync
    HAS_STEALTH = True
except ImportError:
    HAS_STEALTH = False

from core.base_scraper import BaseScraper
from core.utils import get_random_wait, parse_taobao_meta

class TaobaoScraper(BaseScraper):
    """淘宝评价爬虫类"""
    
    def __init__(self, output_name: Optional[str] = None):
        super().__init__(name="taobao", output_name=output_name)
        self.seen_uids = set()
        self.browser = None
        self.context = None
        self.page = None
        self.playwright = None
        
    def _init_browser(self):
        """初始化浏览器"""
        self.logger.info("正在启动浏览器...")
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=self.config.common.HEADLESS)
        
        # 随机选择 User-Agent
        user_agent = random.choice(self.config.common.USER_AGENTS)
        
        self.context = self.browser.new_context(
            storage_state=str(self.config.taobao.AUTH_FILE),
            user_agent=user_agent,
            viewport={'width': 1920, 'height': 1080}
        )
        self.page = self.context.new_page()
        
        # 启用 Stealth 模式
        if HAS_STEALTH:
            stealth_sync(self.page)
            self.logger.info("✓ 已启用 Stealth 防检测模式")
            
        self.logger.info("✓ 浏览器启动成功")
    
    def _goto_review_page(self, url: str):
        """访问商品页并进入评价区"""
        self.logger.info(f"正在访问商品页...")
        self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(get_random_wait(self.config.taobao.PAGE_LOAD_WAIT))
        
        # [NEW] 检查是否被滑块 (TMD机制) 拦截
        if "_____tmd_____" in self.page.url or "sec.taobao.com" in self.page.url or self.page.locator("#baxia-dialog, iframe[src*='baxia']").count() > 0:
            self.logger.error("❌ [拦截警告] 检测到淘宝的滑块验证 (TMD风控)！")
            if self.config.common.HEADLESS:
                self.logger.error("👉 当前处于【无头模式(Headless)】，无法显示滑块供您操作。")
                self.logger.error("💡 解决方案：请在 Dashboard 中取消勾选【开启无头模式】，重新运行并在弹出的浏览器内手动滑动验证块！")
                raise Exception("遭遇淘宝滑块验证，无法在无头模式下继续")
            else:
                self.logger.warning("👉 请立即在弹出的浏览器窗口中【手动完成滑块验证】！(等待 60 秒)")
                try:
                    # 等待滑块消失且评价标签出现
                    self.page.wait_for_selector("div[class*='tabDetailItemTitle--'], .rc-tabs-tab-btn", state="visible", timeout=60000)
                    self.logger.info("✓ 感谢配合，已检测到您手动通过了验证，继续抓取...")
                    time.sleep(2)  # 给页面一点渲染时间
                except:
                    raise Exception("等待用户手动滑动验证超时")
        
        # 点击"用户评价"标签
        try:
            review_tab = self.page.get_by_text("用户评价", exact=False).first
            if review_tab.is_visible():
                try:
                    review_tab.click(force=True, timeout=10000)
                except:
                    self.page.evaluate("el => el.click()", review_tab.element_handle())
                
                time.sleep(get_random_wait(self.config.taobao.PAGE_LOAD_WAIT))
                self.logger.info("✓ 已切换到用户评价标签")
            
            # 点击"查看全部评价"
            show_all = self.page.locator(self.config.taobao.SELECTORS['show_all_button']).filter(has_text="查看全部评价").first
            if show_all.is_visible():
                try:
                    show_all.click(force=True, timeout=5000)
                except:
                    self.page.evaluate("el => el.click()", show_all.element_handle())
                    
                time.sleep(get_random_wait(self.config.taobao.PAGE_LOAD_WAIT))
                self.logger.info("✓ 已进入全量评价模式")
                
        except Exception as e:
            self.logger.warning(f"⚠️  初始化评价区时出现问题: {e}")
            self.logger.warning("继续尝试抓取...")
    
    def _expand_folded_reviews(self) -> bool:
        """展开折叠的评价"""
        try:
            fold_btn = self.page.locator(self.config.taobao.SELECTORS['fold_button'])
            if fold_btn.is_visible():
                self.logger.info(">>> 发现折叠区域，正在解锁隐藏评价...")
                fold_btn.click()
                time.sleep(get_random_wait(self.config.taobao.CLICK_WAIT))
                return True
        except Exception as e:
            self.logger.debug(f"检查折叠区域时出错: {e}")
        return False
    
    def _get_element_text(self, locator, default=""):
        """安全获取元素文本"""
        try:
            if locator.count() > 0:
                return locator.first.inner_text().strip()
        except:
            pass
        return default

    def _get_element_images(self, locator):
        """获取评价图片列表"""
        images = []
        try:
            if locator.count() > 0:
                for img in locator.all():
                    src = img.get_attribute("src")
                    if src:
                        if "_" in src and (".jpg" in src or ".png" in src):
                            src = src.split('_')[0]
                        if src.startswith('//'):
                            src = 'https:' + src
                        images.append(src)
        except:
            pass
        return images

    def _extract_reviews(self) -> List[Dict[str, Any]]:
        """提取当前页面的所有评价"""
        items = self.page.locator(self.config.taobao.SELECTORS['comment_card']).all()
        extracted_data = []
        
        for item in items:
            try:
                user = self._get_element_text(item.locator(self.config.taobao.SELECTORS['user_name']), "匿名用户")
                meta = self._get_element_text(item.locator(self.config.taobao.SELECTORS['meta_info']))
                content = self._get_element_text(item.locator(self.config.taobao.SELECTORS['content']).first)
                rating_text = self._get_element_text(item.locator(self.config.taobao.SELECTORS['rating']))
                
                date, sku = parse_taobao_meta(meta)
                review_images = self._get_element_images(item.locator(self.config.taobao.SELECTORS['images']))
                
                append_content = ""
                append_images = []
                append_box = item.locator(self.config.taobao.SELECTORS['append_box'])
                if append_box.count() > 0:
                    append_content = self._get_element_text(append_box.locator(self.config.taobao.SELECTORS['append_content']))
                    append_images = self._get_element_images(append_box.locator(self.config.taobao.SELECTORS['append_images']))
                
                uid = f"{user}_{content[:20]}_{date}"
                if uid not in self.seen_uids:
                    self.seen_uids.add(uid)
                    extracted_data.append({
                        "用户名": user,
                        "评价日期": date,
                        "评分": rating_text,
                        "初次评价": content,
                        "评价图片": ", ".join(review_images),
                        "追评内容": append_content,
                        "追评图片": ", ".join(append_images),
                        "产品规格": sku,
                        "原始元数据": meta.replace('\n', ' ')
                    })
            except Exception as e:
                self.logger.debug(f"提取单条评价失败: {e}")
                continue
        
        return extracted_data
    
    def scrape(self, url: str, target_count: int) -> pd.DataFrame:
        """开始抓取评价"""
        final_data = []
        try:
            self._init_browser()
            self._goto_review_page(url)
            
            retry_count = 0
            pbar = tqdm(total=target_count, desc=f"{self.name} 抓取进度", unit="条")
            
            while len(final_data) < target_count:
                self._expand_folded_reviews()
                batch_data = self._extract_reviews()
                
                if batch_data:
                    for item in batch_data:
                        if len(final_data) < target_count:
                            final_data.append(item)
                            pbar.update(1)
                    retry_count = 0
                else:
                    retry_count += 1
                
                if len(final_data) >= target_count:
                    break
                
                # 执行滚动
                self.page.mouse.wheel(0, self.config.taobao.SCROLL_DISTANCE)
                time.sleep(get_random_wait(self.config.taobao.SCROLL_WAIT))
                
                if retry_count > self.config.taobao.MAX_RETRIES:
                    self.logger.info("页面已到底，或无更多新评价加载")
                    break
            
            pbar.close()
            return pd.DataFrame(final_data) if final_data else None
            
        finally:
            self._close_browser()

    def _close_browser(self):
        """关闭浏览器"""
        if self.browser:
            try:
                self.browser.close()
                self.logger.info("✓ 浏览器已关闭")
            except:
                pass
        if self.playwright:
            try:
                self.playwright.stop()
            except:
                pass
