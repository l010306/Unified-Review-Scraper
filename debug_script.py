import time
from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        # Load auth state if exists
        auth_file = "/Users/lidachuan/Desktop/Project/GitHub/scraper/auth.json"
        try:
            with open(auth_file) as f:
                context = browser.new_context(storage_state=auth_file)
        except Exception:
            pass
        
        page = context.new_page()
        print("Navigating...")
        # Load the user's full URL
        url = "https://detail.tmall.com/item.htm?id=710360265651&mi_id=00001TJznfor1jIG2tLBDMXGz2NSOV5k2NwHE2f6mZ26x5M&pvid=132e3503-7f0b-46ae-92a0-c1110d28a8a3&scm=1007.40986.467924.0&skuId=6033784649898&spm=a21bo.tmall%2Fa.201876.d21.6638c3d5AD4qSa"
        page.goto(url)
        time.sleep(5)
        
        # Scroll a bit
        page.evaluate("window.scrollBy(0, 800)")
        time.sleep(3)
        
        # Take a screenshot
        page.screenshot(path="/Users/lidachuan/Desktop/Project/GitHub/scraper/debug_new_url.png", full_page=True)
        print("Screenshot saved to debug_new_url.png")
        
        # Print some HTML to see if eval tab exists
        tabs = page.query_selector_all("div[class*='tabDetailItemTitle--'], .rc-tabs-tab-btn")
        print(f"Found {len(tabs)} tabs matching the review tab selector.")
        for tab in tabs:
            print(f"- {tab.inner_text()}")
            
        # Get outer HTML for debugging if no tabs
        if not tabs:
            with open("/Users/lidachuan/Desktop/Project/GitHub/scraper/debug_new_url.html", "w") as f:
                f.write(page.evaluate("document.body.innerHTML"))
            print("Saved body innerHTML")

        browser.close()

if __name__ == "__main__":
    main()
