"""Command-line entry point for the price tracker."""
from __future__ import annotations
import argparse
import sqlite3
import sys
from config import DATABASE_PATH, configure_logging
from database import add_product, initialise_database, list_products, price_history
from trackers import ProductUrlError, detect_product_url

def format_inr(paise: int | None) -> str:
    return "Not available" if paise is None else f"₹{paise / 100:,.2f}"

def command_list() -> int:
    products = list_products()
    if not products:
        print("No products are tracked yet. Add one with: python main.py add \"<product-url>\"")
        return 0
    for product in products:
        print(f"[{product['id']}] {product['name']} ({product['platform']})")
        print(f"    {product['url']}\n    Added: {product['date_added']}")
    return 0

def command_history(product_id: int) -> int:
    rows = price_history(product_id)
    if not rows:
        print(f"No price records found for product ID {product_id}.")
        return 0
    for row in rows:
        print(f"{row['checked_at']} | price: {format_inr(row['price_paise'])} | MRP: {format_inr(row['original_price_paise'])} | availability: {row['availability'] or 'Unknown'}")
    return 0

def command_add(raw_url: str) -> int:
    try:
        product_url = detect_product_url(raw_url)
    except ProductUrlError as error:
        print(f"Cannot add product: {error}", file=sys.stderr)
        return 2
    try:
        product_id = add_product(
            name=f"Pending {product_url.platform} product",
            platform=product_url.platform,
            url=product_url.url,
        )
    except sqlite3.IntegrityError:
        print("This product URL is already being tracked.", file=sys.stderr)
        return 2

    print(f"Added product [{product_id}] from {product_url.platform}.")
    print("Its name and price will be fetched during the first successful check.")
    return 0

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Amazon and Flipkart price tracker")
    subcommands = parser.add_subparsers(dest="command")
    subcommands.add_parser("init", help="Create the local SQLite database")
    subcommands.add_parser("list", help="List tracked products")
    history = subcommands.add_parser("history", help="Show a product's saved price history")
    history.add_argument("product_id", type=int)
    subcommands.add_parser("add", help="Add an Amazon India or Flipkart product URL").add_argument("url")
    subcommands.add_parser("check", help="Coming in Phases 3–5: check all prices")
    return parser

def main() -> int:
    logger = configure_logging()
    parser = build_parser()
    args = parser.parse_args()
    initialise_database()
    if args.command in (None, "init"):
        print(f"Database is ready: {DATABASE_PATH}")
        if args.command is None:
            parser.print_help()
        return 0
    if args.command == "list": return command_list()
    if args.command == "history": return command_history(args.product_id)
    if args.command == "add": return command_add(args.url)
    if args.command == "check":
        print("Price checks will be enabled after the Amazon and Flipkart extractors are tested.")
        return 2
    logger.error("Unknown command: %s", args.command)
    return 2

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except sqlite3.Error as error:
        configure_logging().exception("Database error: %s", error)
        print(f"Database error: {error}", file=sys.stderr)
        raise SystemExit(1)
