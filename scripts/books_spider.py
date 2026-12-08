import sys
from pathlib import Path

# scrapy runspider puts scripts/ on sys.path, not the project root — add the root
# so the proven parsers import exactly as they do in the -m runners.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scrapy

from scripts.phase2_list_parse import next_page_url, parse_list_page
from src.parsers import parse_detail_page

MYSTERY_URL = "https://books.toscrape.com/catalogue/category/books/mystery_3/index.html"

class BooksSpider(scrapy.Spider):
    name = "books"
    custom_settings = {
        "USER_AGENT": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0 Safari/537.36",

        "DOWNLOAD_DELAY": 1,
        "CONCURRENT_REQUESTS": 1,
        "ROBOTSTXT_OBEY": True, 
        "RETRY_TIMES": 2,
        "LOG_LEVEL": "INFO",
    }
    start_urls =[MYSTERY_URL]


    def parse(self, response):
        # parse_list_page takes raw HTML; next_page_url takes a parsed soup —
        # build the soup once and use each helper the way Phase 2 defined it.
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(response.text, "html.parser")
        rows = parse_list_page(response.text, response.url)
        for row in rows:
            yield scrapy.Request(row["detail_url"], callback=self.parse_detail,
                                meta={"list_row": row})
        nxt = next_page_url(soup, response.url)
        if nxt:
            yield response.follow(nxt, callback=self.parse)

    def parse_detail(self, response):
        detail = parse_detail_page(response.text)
        yield {**response.meta["list_row"], **detail}