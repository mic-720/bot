"""Platform-specific page extraction modules live in this package."""

from .detection import ProductUrl, ProductUrlError, detect_product_url

__all__ = ["ProductUrl", "ProductUrlError", "detect_product_url"]
