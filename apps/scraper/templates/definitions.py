"""Scraper v4.0 — 52 pre-built templates for popular websites.

Facade module kept for import compatibility: the template definition groups
live in the sibling ``definitions_*`` modules and are concatenated below in
their original order.
"""

from .definitions_ecommerce import TEMPLATES_ECOMMERCE
from .definitions_listings import TEMPLATES_LISTINGS
from .definitions_services import TEMPLATES_SERVICES
from .definitions_social import TEMPLATES_SOCIAL
from .definitions_universal import TEMPLATES_UNIVERSAL

TEMPLATES = [
    *TEMPLATES_ECOMMERCE,
    *TEMPLATES_SOCIAL,
    *TEMPLATES_LISTINGS,
    *TEMPLATES_SERVICES,
    *TEMPLATES_UNIVERSAL,
]

__all__ = [
    "TEMPLATES",
    "TEMPLATES_ECOMMERCE",
    "TEMPLATES_SOCIAL",
    "TEMPLATES_LISTINGS",
    "TEMPLATES_SERVICES",
    "TEMPLATES_UNIVERSAL",
]
