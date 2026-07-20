"""Platform-specific page extraction modules live in this package."""

from .detection import ProductUrl, ProductUrlError, detect_product_url
from .models import AntiBotError, ProductDetails, ProductFetchError

__all__ = [
    "AntiBotError",
    "ProductDetails",
    "ProductFetchError",
    "ProductUrl",
    "ProductUrlError",
    "detect_product_url",
]
