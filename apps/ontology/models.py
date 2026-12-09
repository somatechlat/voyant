"""
Ontology Engine — Django ORM models.

Covers SRS §5.1–5.4: Object Types, Properties, Object Instances,
Link Types, and Link Instances.

All models inherit TenantModel for multi-tenancy and UUIDModel for
consistent primary keys, following the enterprise patterns established
in apps/core/models.py.
"""

from __future__ import annotations

# Model classes are defined in sibling modules and re-exported here so that
# ``apps.ontology.models.X`` keeps working and Django's app registry sees
# every model class exactly once.
# ``models``, ``TenantModel`` and ``UUIDModel`` are re-exported too so the
# module's public surface matches the pre-split module exactly.
from django.db import models  # noqa: F401

from apps.core.models import TenantModel, UUIDModel  # noqa: F401
from apps.ontology.models_catalog import (  # noqa: F401
    PIIDetection,
    QualityScore,
)
from apps.ontology.models_core import (  # noqa: F401
    Cardinality,
    Link,
    LinkType,
    Object,
    ObjectType,
    ObjectTypeGroup,
    Property,
    PropertyType,
)
from apps.ontology.models_schema import (  # noqa: F401
    ActionType,
    Function,
    Interface,
    SharedProperty,
    StructType,
    ValueType,
)

# Re-export ActionExecution so Django's migration framework discovers it.
# Load order is deliberate: this must come after the model re-exports above.
from apps.ontology.action_executor import ActionExecution  # isort: skip  # noqa: E402, F401
