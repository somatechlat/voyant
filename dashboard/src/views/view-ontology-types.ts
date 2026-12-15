// Structural split (650-line rule): declarations moved verbatim from view-ontology.ts.

/* ── Interfaces ─────────────────────────────────────────────────────────── */

interface ObjectType {
    id: string;
    name: string;
    description: string;
    version: number;
    property_count: number;
    instance_count: number;
    tenant_id: string;
    created_at: string;
    properties?: PropertyDef[];
}

interface PropertyDef {
    id: string;
    name: string;
    property_type: string;
    required: boolean;
    default_value?: unknown;
    validation_rules?: unknown;
}

interface LinkType {
    id: string;
    name: string;
    source_type: string;
    target_type: string;
    cardinality: string;
    instance_count?: number;
}

interface ObjectInstance {
    id: string;
    object_type: string;
    object_type_name?: string;
    properties: Record<string, unknown>;
    version: number;
    tenant_id: string;
    created_at: string;
}

interface LinkInstance {
    id: string;
    link_type: string;
    link_type_name: string;
    source_object: string;
    target_object: string;
    properties: Record<string, unknown>;
    tenant_id: string;
}

type TableSubTab = 'object-types' | 'object-instances' | 'link-types' | 'link-instances';
type MainView = 'table' | 'grid' | 'graph' | 'builders';
type DetailTarget =
    | { kind: 'type'; data: ObjectType }
    | { kind: 'instance'; data: ObjectInstance }
    | null;

/* ── Builder Interfaces ───────────────────────────────────────────────── */

interface FilterCondition {
    id: string;
    field: string;
    operator: '=' | '!=' | '>' | '<' | '>=' | '<=' | 'contains' | 'starts_with' | 'ends_with';
    value: string;
}

interface TypePropertyForm {
    name: string;
    property_type: string;
    required: boolean;
    default_value: string;
    validation_regex: string;
    validation_min: string;
    validation_max: string;
}

interface ActionParamForm {
    name: string;
    param_type: string;
    required: boolean;
    default_value: string;
}

interface ActionRuleForm {
    rule_type: string;
    field: string;
    expected_value: string;
}

interface SideEffectForm {
    effect_type: string;
    url: string;
    channel: string;
}

interface UndoRuleForm {
    rule_type: string;
    field: string;
}

interface ActionTypeDef {
    id: string;
    name: string;
    description: string;
    parameters: any[];
    rules: any[];
    side_effects: any[];
    undoable: boolean;
    status: string;
}

interface FunctionDef {
    id: string;
    name: string;
    language: string;
    source_code: string;
    entry_point: string;
    input_schema: any;
    output_schema: any;
    status: string;
}

const PROPERTY_TYPES = ['string', 'integer', 'float', 'boolean', 'date', 'timestamp', 'enum', 'array', 'map', 'struct', 'geopoint'] as const;
const FILTER_OPERATORS = ['=', '!=', '>', '<', '>=', '<=', 'contains', 'starts_with', 'ends_with'] as const;
const PARAM_TYPES = ['string', 'integer', 'float', 'boolean', 'array', 'object', 'enum', 'date', 'timestamp'] as const;
const RULE_TYPES = ['status_check', 'field_exists', 'field_value', 'permission_check'] as const;
const SIDE_EFFECT_TYPES = ['notification', 'webhook', 'audit_log', 'field_update'] as const;
const UNDO_RULE_TYPES = ['status_revert', 'field_revert'] as const;

const PYTHON_TEMPLATE = `def handler(input_data):
    """Process input and return result."""
    return {"status": "ok", "received": input_data}
`;

const TYPESCRIPT_TEMPLATE = `export function handler(inputData: Record<string, any>) {
    // Process input and return result
    return { status: "ok", received: inputData };
}
`;


export type {
    ObjectType,
    PropertyDef,
    LinkType,
    ObjectInstance,
    LinkInstance,
    TableSubTab,
    MainView,
    DetailTarget,
    FilterCondition,
    TypePropertyForm,
    ActionParamForm,
    ActionRuleForm,
    SideEffectForm,
    UndoRuleForm,
    ActionTypeDef,
    FunctionDef,
};

export {
    PROPERTY_TYPES,
    FILTER_OPERATORS,
    PARAM_TYPES,
    RULE_TYPES,
    SIDE_EFFECT_TYPES,
    UNDO_RULE_TYPES,
    PYTHON_TEMPLATE,
    TYPESCRIPT_TEMPLATE,
};
