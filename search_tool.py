from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

def search_with_playwright(query: str) -> str:
    """
    使用 Playwright 无头浏览器访问 DuckDuckGo HTML 版进行搜索。
    返回前 4 条结果的文本摘要。
    """
    print(f"DEBUG: 正在搜索 -> {query}")
    try:
        with sync_playwright() as p:
            # browser = p.chromium.launch(headless=True)
            browser = p.chromium.launch(headless=False, slow_mo=1000)
            # print("browser launched")
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            )
            page = context.new_page()
            
            url = f"https://html.duckduckgo.com/html/?q={query}"
            page.goto(url, wait_until="domcontentloaded")

            content = page.content()
            browser.close()
            
            soup = BeautifulSoup(content, 'html.parser')
            results = []
            
            for result in soup.select('.result__body')[:4]:
                text = result.get_text(strip=True)
                if text:
                    results.append(f"- {text}")
            
            if not results:
                return "未找到相关搜索结果，可能是由于反爬虫限制或关键词无结果。"
                
            return "\n".join(results)
            
    except Exception as e:
        return f"搜索工具执行出错: {str(e)}"


if __name__ == "__main__":
    search_with_playwright("MCP")