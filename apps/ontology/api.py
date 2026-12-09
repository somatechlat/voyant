"""Ontology API — Django Ninja REST endpoints for v4.0 ontology engine.

Covers: Object Types, Properties, Interfaces, StructTypes, SharedProperties,
ValueTypes, ActionTypes, Functions, Objects, Links, Traversal.
"""

from __future__ import annotations

import logging
from typing import Any  # noqa: F401

from ninja import Router, Schema  # noqa: F401
from ninja.errors import HttpError  # noqa: F401

from apps.core.middleware import get_tenant_id  # noqa: F401
from apps.core.security.auth import require_permission  # noqa: F401

# The endpoint functions and schemas were split into the api_*.py and schemas
# sibling modules; they are imported here (which registers every route on the
# shared ontology_router) and re-exported so all pre-split import paths keep
# resolving exactly as before.
from apps.ontology.api_actions import (  # noqa: F401
    create_action_type,
    create_function,
    delete_action_type,
    delete_function,
    get_action_type,
    get_function,
    list_action_types,
    list_functions,
    update_action_type,
    update_function,
)
from apps.ontology.api_catalog import (  # noqa: F401
    compute_quality,
    detect_pii,
    get_quality_score,
)
from apps.ontology.api_groups import (  # noqa: F401
    add_type_to_group,
    create_object_type_group,
    delete_object_type_group,
    get_object_type_group,
    list_object_type_groups,
    remove_type_from_group,
    update_object_type_group,
)
from apps.ontology.api_objects import (  # noqa: F401
    batch_create_objects,
    create_link,
    create_link_type,
    create_object,
    delete_link,
    delete_link_type,
    delete_object,
    get_link_type,
    get_object,
    list_link_types,
    list_links,
    list_objects,
    traverse_object,
    update_link_type,
    update_object,
    upsert_objects,
)
from apps.ontology.api_properties import (  # noqa: F401
    create_shared_property,
    create_value_type,
    delete_shared_property,
    delete_value_type,
    get_shared_property,
    get_value_type,
    list_shared_properties,
    list_value_types,
    update_shared_property,
    update_value_type,
)
from apps.ontology.api_query import (  # noqa: F401
    _build_query_filter,
    aggregate_objects,
    diff_dataset_versions,
    list_dataset_versions,
    query_dataset_version,
    query_interface,
)
from apps.ontology.api_router import ontology_router  # noqa: F401
from apps.ontology.api_types import (  # noqa: F401
    create_interface,
    create_object_type,
    create_struct_type,
    delete_interface,
    delete_object_type,
    delete_struct_type,
    get_interface,
    get_object_type,
    get_struct_type,
    list_interfaces,
    list_object_types,
    list_struct_types,
    update_interface,
    update_object_type,
    update_struct_type,
)
from apps.ontology.models import (  # noqa: F401
    ActionType,
    Function,
    Interface,
    Link,
    Object,
    ObjectType,
    PIIDetection,
    Property,
    QualityScore,
    SharedProperty,
    StructType,
    ValueType,
)
from apps.ontology.schemas import (  # noqa: F401
    ActionTypeOut,
    AggregationIn,
    BatchCreateIn,
    ComputeQualityIn,
    CreateActionTypeIn,
    CreateFunctionIn,
    CreateInterfaceIn,
    CreateLinkIn,
    CreateLinkTypeIn,
    CreateObjectIn,
    CreateObjectTypeIn,
    CreateSharedPropertyIn,
    CreateStructTypeIn,
    CreateValueTypeIn,
    FunctionOut,
    InterfaceOut,
    InterfaceQueryIn,
    LinkOut,
    ObjectOut,
    ObjectTypeGroupIn,
    ObjectTypeGroupOut,
    ObjectTypeOut,
    PIIDetectIn,
    PIIDetectionOut,
    PropertyOut,
    QualityReportOut,
    QualityScoreOut,
    SharedPropertyOut,
    StructTypeOut,
    TraverseIn,
    UpdateActionTypeIn,
    UpdateFunctionIn,
    UpdateInterfaceIn,
    UpdateLinkTypeIn,
    UpdateObjectIn,
    UpdateObjectTypeIn,
    UpdateSharedPropertyIn,
    UpdateStructTypeIn,
    UpdateValueTypeIn,
    UpsertIn,
    ValueTypeOut,
)

logger = logging.getLogger(__name__)
