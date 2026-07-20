"""Notification extension point. Version 1 only logs notifications."""
from __future__ import annotations
import logging
from typing import Protocol

class Notifier(Protocol):
    def new_lowest_price(self, product_name: str, price_text: str) -> None: ...

class LoggingNotifier:
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger
    def new_lowest_price(self, product_name: str, price_text: str) -> None:
        self.logger.info("NEW LOWEST PRICE: %s is now %s", product_name, price_text)

