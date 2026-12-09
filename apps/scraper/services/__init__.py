"""
Scraper anti-bot services.

Provides proxy rotation and browser fingerprint randomization for
bypassing anti-bot protections.
"""

from apps.scraper.services.fingerprint import (
    BrowserFingerprint,
    apply_to_context,
    apply_to_page,
    fingerprint_to_headers,
    generate_fingerprint,
)
from apps.scraper.services.proxy_manager import (
    BrightDataIntegration,
    OxylabsIntegration,
    ProxyEntry,
    ProxyManager,
    ProxyStats,
    SmartProxyIntegration,
)

__all__ = [
    # Proxy management
    "ProxyManager",
    "ProxyEntry",
    "ProxyStats",
    "BrightDataIntegration",
    "SmartProxyIntegration",
    "OxylabsIntegration",
    # Browser fingerprinting
    "BrowserFingerprint",
    "generate_fingerprint",
    "apply_to_page",
    "apply_to_context",
    "fingerprint_to_headers",
]
