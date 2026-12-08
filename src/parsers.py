from urllib.parse import urljoin

from bs4 import BeautifulSoup

def _text(el):
    """Text of a tag, or None when the tag is missing — never crash on a missing field."""
    return el.get_text(strip=True) if el else None

def parse_list_page(html, page_url):
    """One list page -> list of {title, detail_url, price_text} rows."""
    soup = BeautifulSoup(html, "html.parser")
    books = []
    for article in soup.select("article.product_pod"):
        a = article.select_one("h3 a")
        price = article.select_one("p.price_color")
        books.append({
            "title": a["title"],
            "detail_url": urljoin(page_url, a["href"]),
            "price_text": price.get_text(strip=True) if price else None,
        })
    return books

def parse_detail_page(html):
    """One detail page -> full record (title, price, availability, description, UPC, ...)."""

    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("div.product_main")

    table = {}
    for tr in soup.select("table.table.table-striped tr"):
        th = tr.select_one("th")
        td = tr.select_one("td")
        if th and td:
            table[th.get_text(strip=True)] = td.get_text(strip=True)
    desc = soup.select_one("#product_description")
    desc_p = desc.find_next_sibling("p") if desc else None
    crumbs = [a.get_text(strip=True) for a in soup.select("ul.breadcrumb li a")]
    rating = soup.select_one("p.star-rating")

    return {
        "title": _text(main.select_one("h1")) if main else None,
        "price_text": _text(main.select_one("p.price_color")) if main else None,
        "availability_text": _text(main.select_one("p.instock.availability")) if main else None,
        "description": desc_p.get_text(strip=True) if desc_p else None,
        "upc": table.get("UPC"),
        "product_type": table.get("Product Type"),
        "reviews": table.get("Number of reviews"),
        "category": crumbs[-1] if crumbs else None,
        "rating": rating["class"][1] if rating and len(rating["class"]) > 1 else None
    }
    
def next_page_url(soup, page_url):
    """Full URL of the next list page, or None when this is the last page."""
    nxt = soup.select_one("ul.pager li.next a")
    return urljoin(page_url, nxt["href"]) if nxt else None

