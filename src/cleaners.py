import re

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

def clean_price(price_text):
    """'£45.17' -> 45.17. None when missing or unparseable — never guess."""
    if not price_text:
        return None
    try:
        return float(price_text.replace("£", "").replace(",", "").strip())
    except ValueError:
        return None

def clean_stock(availability_text):
    """'In stock (19 available)' -> 19; 'Out of stock' -> 0; None when unknown."""
    if not availability_text:
        return None
    if "out of stock" in availability_text.lower():
        return 0
    m = re.search(r"\((\d+)\s+available\)", availability_text)
    return int(m.group(1)) if m else None

def clean_rating(rating_word):
    """'Two' -> 2. None when missing or unknown."""
    return RATING_WORDS.get(rating_word)

def clean_reviews(reviews_text):
    """'0' -> 0. None when missing or unparseable."""
    if reviews_text is None:
        return None
    try:
        return int(str(reviews_text).strip())
    except ValueError:
        return None

def clean_row(row):
    """One raw detail row -> (clean row, None) or (None, reject reason)."""
    title = (row.get("title") or "").strip() or None
    upc = (row.get("upc") or "").strip() or None
    price = clean_price(row.get("price_text"))
    stock = clean_stock(row.get("availability_text"))

    if not title:
        return None, "missing_title"
    if not upc:
        return None, "missing_upc"
    if price is None:
        return None, "missing_price"
    if price <= 0:
        return None, "price_not_positive"
    if stock is None:
        return None, "stock_count_missing"

    return {
        "title": title,
        "upc": upc,
        "price": price,
        "stock": stock,
        "category": (row.get("category") or "").strip() or None,
        "rating": clean_rating(row.get("rating")),
        "reviews": clean_reviews(row.get("reviews")),
        "description": (row.get("description")or "").strip() or None,
        "detail_url": row.get("detail_url"),
    }, None

