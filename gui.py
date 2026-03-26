import streamlit as st
import pandas as pd
import os
import sys
import logging
import time
from datetime import datetime
from pathlib import Path
from io import StringIO
import threading

# 导入项目模块
from core.config import Config
from scrapers.taobao import TaobaoScraper
from scrapers.oliveyoung import OliveYoungScraper
from scrapers.taobao_login import login_and_save

# 配置页面
st.set_page_config(
    page_title="UnifiedReviewScraper Dashboard",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 自定义 CSS 提升高级感
st.markdown("""
<style>
    .main {
        background-color: #0e1117;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #ff4b4b;
        color: white;
        font-weight: bold;
    }
    .stDownloadButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
    }
    .log-container {
        background-color: #1e1e1e;
        color: #d4d4d4;
        padding: 10px;
        border-radius: 5px;
        font-family: monospace;
        height: 300px;
        overflow-y: auto;
    }
</style>
""", unsafe_allow_html=True)

# 日志捕获类
class StreamlitLogHandler(logging.Handler):
    def __init__(self, log_area):
        super().__init__()
        self.log_area = log_area
        self.log_buffer = []

    def emit(self, record):
        msg = self.format(record)
        self.log_buffer.append(msg)
        # 仅保留最后 100 行
        if len(self.log_buffer) > 100:
            self.log_buffer.pop(0)
        self.log_area.code("\n".join(self.log_buffer))

def main():
    st.title("🔍 UnifiedReviewScraper Dashboard")
    st.markdown("---")

    # 侧边栏配置
    st.sidebar.header("📋 任务配置")
    
    site = st.sidebar.selectbox(
        "选择目标站点",
        ["taobao", "oliveyoung"],
        format_func=lambda x: "淘宝/天猫 (Taobao)" if x == "taobao" else "Olive Young (韩国)"
    )

    default_url = Config.taobao.DEFAULT_TARGET_URL if site == "taobao" else Config.oliveyoung.DEFAULT_TARGET_URL
    url = st.sidebar.text_input("商品详情页 URL", value=default_url)
    
    count = st.sidebar.number_input(
        "抓取数量", 
        min_value=1, 
        max_value=1000, 
        value=Config.taobao.DEFAULT_TARGET_COUNT if site == "taobao" else Config.oliveyoung.DEFAULT_TARGET_COUNT
    )
    if site == "taobao":
        headless = st.sidebar.checkbox("开启无头模式", value=False)
        if headless:
            st.sidebar.warning("⚠️ **强烈建议关闭无头模式**！\n淘宝反爬极严，后台静默运行极易被滑块拦截导致任务失败。")
    else:
        headless = st.sidebar.checkbox("开启无头模式", value=True)
    
    output_suffix = st.sidebar.text_input("文件名标识 (可选)", value="gui_run")

    st.sidebar.markdown("---")
    start_btn = st.sidebar.button("🚀 开始抓取任务")

    st.sidebar.markdown("---")
    st.sidebar.subheader("🔧 辅助工具")
    if st.sidebar.button("📱 淘宝扫码重新登录", help="在弹出的浏览器窗口中用手机淘宝APP扫码"):
        old_headless = Config.common.HEADLESS
        Config.common.HEADLESS = False  # 必须开启非无头模式才能扫码
        try:
            with st.spinner("正在启动浏览器（如果未弹出，请检查任务栏），请扫码..."):
                login_and_save()
            st.sidebar.success("🎉 登录成功！状态已更新。")
        except Exception as e:
            st.sidebar.error(f"❌ 登录遇到问题: {e}")
        finally:
            Config.common.HEADLESS = old_headless

    st.sidebar.markdown("---")
    
    # 主界面分为两个标签页
    tab_scrape, tab_manage = st.tabs(["🚀 抓取任务 (Scrape)", "🗂️ 本地数据管理 (Data Management)"])

    with tab_scrape:
        col1, col2 = st.columns([2, 1])

        with col1:
            st.subheader("📝 实时日志")
            log_area = st.empty()
            log_area.code("等待任务启动...", language="text")
    
        with col2:
            st.subheader("📊 任务状态")
            status_container = st.container()
            progress_bar = st.progress(0)
            status_text = st.empty()
    
        # 结果展示区
        st.markdown("---")
        st.subheader("📦 抓取结果预览")
        result_area = st.empty()
    
        if start_btn:
            # 重置环境
            Config.common.HEADLESS = headless
            Config.ensure_dirs()
            
            # 设置记录器
            logger = logging.getLogger(site)
            # 移除旧 handler 防止重复
            for handler in logger.handlers[:]:
                logger.removeHandler(handler)
                
            handler = StreamlitLogHandler(log_area)
            handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
    
            try:
                status_text.info(f"正在初始化 {site} 爬虫...")
                progress_bar.progress(10)
                
                if site == "taobao":
                    scraper = TaobaoScraper(output_name=output_suffix)
                else:
                    scraper = OliveYoungScraper(output_name=output_suffix)
                
                status_text.success("爬虫启动成功！请观察日志...")
                progress_bar.progress(30)
                
                # 开始运行
                with st.spinner("数据抓取中，请稍候..."):
                    scraper.run(url=url, target_count=count)
                
                progress_bar.progress(100)
                status_text.success(f"任务完成！数据已保存。")
                
                # 加载并显示最新的 CSV 数据
                data_dir = Config.common.OUTPUT_DIR
                csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv') and output_suffix in f]
                if csv_files:
                    latest_csv = sorted(csv_files, key=lambda x: os.path.getmtime(os.path.join(data_dir, x)), reverse=True)[0]
                    df = pd.read_csv(os.path.join(data_dir, latest_csv))
                    result_area.dataframe(df, use_container_width=True)
                    
                    # 提供下载按钮
                    with col2:
                        st.markdown("### 📥 下载数据")
                        with open(os.path.join(data_dir, latest_csv), "rb") as f:
                            st.download_button(
                                label="下载完整 CSV",
                                data=f,
                                file_name=latest_csv,
                                mime="text/csv"
                            )
                else:
                    result_area.warning("未抓取到有效数据，请检查 URL 或日志。")
    
            except Exception as e:
                st.error(f"运行过程中出错: {e}")
                status_text.error("任务失败")
                logger.error(f"GUI Error: {e}")

    with tab_manage:
        st.subheader("📂 历史数据管理")
        data_dir = Config.common.OUTPUT_DIR
        Config.common.ensure_dirs()
        
        csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
        
        if not csv_files:
            st.info("暂无抓取数据，请先在【抓取任务】页运行爬虫。")
        else:
            selected_file = st.selectbox("选择要管理的数据文件", sorted(csv_files, reverse=True))
            file_path = data_dir / selected_file
            
            # 显示文件信息
            file_size = os.path.getsize(file_path) / 1024
            st.caption(f"💾 文件大小: {file_size:.2f} KB | 🕒 最后修改: {datetime.fromtimestamp(os.path.getmtime(file_path)).strftime('%Y-%m-%d %H:%M:%S')}")
            
            try:
                df = pd.read_csv(file_path)
                
                # 可编辑的数据表
                st.markdown("### ✏️ 数据预览与在线编辑")
                st.info("提示：您可以直接双击单元格修改内容；点击左侧复选框勾选行，按 Delete 键可删除；向下滚动到底部可添加新行。")
                edited_df = st.data_editor(
                    df, 
                    use_container_width=True, 
                    num_rows="dynamic",
                    key=f"editor_{selected_file}"
                )
                
                # 操作按钮
                st.markdown("---")
                col_save, col_down, col_del = st.columns(3)
                
                with col_save:
                    if st.button("💾 保存修改到文件", use_container_width=True):
                        edited_df.to_csv(file_path, index=False, encoding='utf-8-sig')
                        st.success(f"✅ 修改已成功保存至 {selected_file}！")
                
                with col_down:
                    csv_data = edited_df.to_csv(index=False, encoding='utf-8-sig')
                    st.download_button(
                        label="📥 下载当前版本", 
                        data=csv_data, 
                        file_name=f"edited_{selected_file}", 
                        mime="text/csv",
                        use_container_width=True
                    )
                
                with col_del:
                    if st.button("🗑️ 彻底删除该文件", type="primary", use_container_width=True):
                        os.remove(file_path)
                        # 同时尝试删除可能同批生成的 json 和 excel
                        stem = Path(file_path).stem
                        for ext in ['.json', '.xlsx']:
                            other_file = data_dir / f"{stem}{ext}"
                            if other_file.exists():
                                os.remove(other_file)
                        st.success("文件已删除！您可以刷新页面。")
                        st.rerun()
                        
            except Exception as e:
                st.error(f"读取文件时出错了: {e}")


if __name__ == "__main__":
    main()
