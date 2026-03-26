import argparse
import sys
from typing import Optional

from core.config import Config
from scrapers.taobao import TaobaoScraper
from scrapers.oliveyoung import OliveYoungScraper

def main():
    parser = argparse.ArgumentParser(description="综合评论爬虫框架")
    subparsers = parser.add_subparsers(dest="site", help="选择要抓取的站点")

    # 1. 淘宝子命令
    taobao_parser = subparsers.add_parser("taobao", help="抓取淘宝/天猫评论")
    taobao_parser.add_argument("--url", type=str, help="商品详情页URL")
    taobao_parser.add_argument("--count", type=int, default=Config.taobao.DEFAULT_TARGET_COUNT, help="抓取数量")
    taobao_parser.add_argument("--output", type=str, help="文件名后缀")
    taobao_parser.add_argument("--headless", action="store_true", help="启用无头模式")

    # 2. Olive Young 子命令
    olive_parser = subparsers.add_parser("oliveyoung", help="抓取韩国 Olive Young 评论")
    olive_parser.add_argument("--url", type=str, help="商品详情页URL")
    olive_parser.add_argument("--count", type=int, default=Config.oliveyoung.DEFAULT_TARGET_COUNT, help="抓取数量")
    olive_parser.add_argument("--output", type=str, help="文件名后缀")
    olive_parser.add_argument("--headless", action="store_true", help="启用无头模式")

    args = parser.parse_args()

    # 基础配置同步
    if args.headless:
        Config.common.HEADLESS = True

    if not args.site:
        parser.print_help()
        sys.exit(0)

    try:
        if args.site == "taobao":
            # 默认使用一个已知结构完整的 URL 兜底
            url = args.url or "https://item.taobao.com/item.htm?id=595843522639"
            scraper = TaobaoScraper(output_name=args.output)
            scraper.run(url=url, target_count=args.count)

        elif args.site == "oliveyoung":
            url = args.url or Config.oliveyoung.DEFAULT_TARGET_URL
            scraper = OliveYoungScraper(output_name=args.output)
            scraper.run(url=url, target_count=args.count)

    except KeyboardInterrupt:
        print("\n\n⚠️ 用户手动中断程序")
    except Exception as e:
        print(f"\n❌ 运行失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
