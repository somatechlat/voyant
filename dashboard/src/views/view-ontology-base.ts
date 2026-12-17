// Structural split (650-line rule): members moved verbatim from view-ontology.ts.

import { LitElement } from 'lit';
import { state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import type { ActionParamForm, ActionRuleForm, ActionTypeDef, DetailTarget, FilterCondition, FunctionDef, LinkInstance, LinkType, MainView, ObjectInstance, ObjectType, PropertyDef, SideEffectForm, TableSubTab, TypePropertyForm, UndoRuleForm } from './view-ontology-types';

export class ViewOntologyBase extends LitElement {
    @state() types: ObjectType[] = [];
    @state() links: LinkType[] = [];
    @state() objectInstances: ObjectInstance[] = [];
    @state() linkInstances: LinkInstance[] = [];
    @state() loading = true;
    @state() loadingInstances = false;
    @state() loadingLinkInstances = false;

    @state() view: MainView = 'table';
    @state() tableSubTab: TableSubTab = 'object-types';
    @state() searchQuery = '';

    @state() detailTarget: DetailTarget = null;
    @state() detailOpen = false;
    @state() detailProperties: PropertyDef[] = [];
    @state() detailPanelTab: 'overview' | 'actions' | 'functions' = 'overview';
    @state() typeActions: ActionTypeDef[] = [];
    @state() typeFunctions: FunctionDef[] = [];
    @state() loadingActions = false;
    @state() loadingFunctions = false;

    @state() selectedInstanceTypeId: string | null = null;

    /* ── Filter Builder State ─────────────────────────────────────────── */
    @state() filterConditions: FilterCondition[] = [];
    @state() filterLogic: 'AND' | 'OR' = 'AND';
    @state() filterTargetType: string = '';
    @state() filterResults: ObjectInstance[] = [];
    @state() filterLoading = false;
    @state() filterBuilderOpen = false;

    /* ── Type Builder State ───────────────────────────────────────────── */
    @state() typeBuilderOpen = false;
    @state() typeName = '';
    @state() typeDescription = '';
    @state() typeProperties: TypePropertyForm[] = [];
    @state() typeSubmitting = false;
    @state() typeShowPreview = false;

    /* ── Action Builder State ─────────────────────────────────────────── */
    @state() actionBuilderOpen = false;
    @state() actionName = '';
    @state() actionDescription = '';
    @state() actionTargetType: string = '';
    @state() actionParams: ActionParamForm[] = [];
    @state() actionRules: ActionRuleForm[] = [];
    @state() actionSideEffects: SideEffectForm[] = [];
    @state() actionUndoable = false;
    @state() actionUndoRules: UndoRuleForm[] = [];
    @state() actionSubmitting = false;

    /* ── Function Editor State ────────────────────────────────────────── */
    @state() functionEditorOpen = false;
    @state() funcEditorOpen = false;
    @state() funcEditorEditing: FunctionDef | null = null;
    @state() functionName = '';
    @state() functionDescription = '';
    @state() functionLanguage: 'python' | 'typescript' = 'python';
    @state() functionSourceCode = '';
    @state() functionInputSchema = '{}';
    @state() functionOutputSchema = '{}';
    @state() functionRunning = false;
    @state() functionOutput = '';
    @state() functionError = '';
    @state() functionSubmitting = false;

    /* ── Edit Instance Modal State ────────────────────────────────────── */
    @state() editInstanceOpen = false;
    @state() editInstanceData: ObjectInstance | null = null;
    @state() editInstanceProps: Record<string, string> = {};
    @state() editInstanceSubmitting = false;

    /* ── Grid Drag-to-Create-Link State ──────────────────────────────── */
    private _gridDragActive = false;
    private _gridDragSourceId = '';
    private _gridDragSourceName = '';
    @state() private _gridDragX = 0;
    @state() private _gridDragY = 0;
    @state() protected _gridDragTargetId = '';

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this._loadData();
    }

    /* ── Data Loading ──────────────────────────────────────────────────── */

    async _loadData() {
        this.loading = true;
        try {
            const [typesRes, linkTypesRes] = await Promise.all([
                api.get<ObjectType[]>('/admin/ontology/types').catch((err: unknown) => {
                    // AC-13-002/005: fetch failure → `unavailable`, never a silent empty list.
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /admin/ontology/types', err);
                    return [] as ObjectType[];
                }),
                api.get<LinkType[]>('/admin/ontology/links').catch((err: unknown) => {
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /admin/ontology/links', err);
                    return [] as LinkType[];
                }),
            ]);
            this.types = typesRes || [];
            this.links = linkTypesRes || [];
        } catch { /* empty */ }
        finally { this.loading = false; }
    }

    async _loadObjectInstances(typeId?: string) {
        this.loadingInstances = true;
        try {
            const params = typeId ? `?object_type_id=${typeId}` : '';
            this.objectInstances = await api.get<ObjectInstance[]>(`/ontology/objects${params}&limit=500`);
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty list.
            this.objectInstances = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ontology/objects', err);
        }
        finally { this.loadingInstances = false; }
    }

    async _loadLinkInstances() {
        this.loadingLinkInstances = true;
        try {
            this.linkInstances = await api.get<LinkInstance[]>('/ontology/links?limit=500');
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty list.
            this.linkInstances = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ontology/links', err);
        }
        finally { this.loadingLinkInstances = false; }
    }

    async _loadTypeProperties(typeId: string) {
        try {
            this.detailProperties = await api.get<PropertyDef[]>(`/ontology/types/${typeId}`).then((r: any) => r.properties || []);
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty list.
            this.detailProperties = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable(`GET /ontology/types/${typeId}`, err);
        }
    }

    async _loadTypeActions(typeId: string) {
        this.loadingActions = true;
        try {
            this.typeActions = await api.get<ActionTypeDef[]>(`/ontology/actions?object_type_id=${typeId}`);
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty list.
            this.typeActions = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ontology/actions', err);
        }
        finally { this.loadingActions = false; }
    }

    async _loadTypeFunctions(typeId: string) {
        this.loadingFunctions = true;
        try {
            this.typeFunctions = await api.get<FunctionDef[]>(`/ontology/functions?object_type_id=${typeId}`);
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty list.
            this.typeFunctions = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ontology/functions', err);
        }
        finally { this.loadingFunctions = false; }
    }

    /* ── Tab switching ─────────────────────────────────────────────────── */

    protected _switchTableTab(tab: TableSubTab) {
        this.tableSubTab = tab;
        this.searchQuery = '';
        if (tab === 'object-instances' && this.objectInstances.length === 0) {
            this._loadObjectInstances(this.selectedInstanceTypeId || undefined);
        }
        if (tab === 'link-instances' && this.linkInstances.length === 0) {
            this._loadLinkInstances();
        }
    }

    /* ── Grid Drag-to-Create-Link ─────────────────────────────────────── */

    protected _onGridCardDragStart(typeId: string, typeName: string, e: DragEvent) {
        this._gridDragActive = true;
        this._gridDragSourceId = typeId;
        this._gridDragSourceName = typeName;
        if (e.dataTransfer) {
            e.dataTransfer.setData('text/plain', typeId);
            e.dataTransfer.effectAllowed = 'link';
        }
    }

    protected _onGridCardDragOver(e: DragEvent) {
        e.preventDefault();
        if (e.dataTransfer) e.dataTransfer.dropEffect = 'link';
    }

    protected _onGridCardDragEnter(typeId: string, e: DragEvent) {
        e.preventDefault();
        this._gridDragTargetId = typeId;
    }

    protected _onGridCardDragLeave() {
        this._gridDragTargetId = '';
    }

    protected _onGridCardDrop(targetId: string, targetName: string, e: DragEvent) {
        e.preventDefault();
        const sourceId = e.dataTransfer?.getData('text/plain') || this._gridDragSourceId;
        if (sourceId && sourceId !== targetId) {
            // Open link builder pre-filled with source and target
            this._openLinkBuilderWith(sourceId, targetName);
        }
        this._gridDragActive = false;
        this._gridDragSourceId = '';
        this._gridDragSourceName = '';
        this._gridDragTargetId = '';
    }

    private _openLinkBuilderWith(sourceTypeName: string, targetTypeName: string) {
        // Find the type objects
        const sourceType = this.types.find(t => t.id === sourceTypeName || t.name === sourceTypeName);
        const targetType = this.types.find(t => t.name === targetTypeName);
        if (sourceType && targetType) {
            this._openTypeDetail(sourceType);
            // Pre-fill link creation — navigate to link type builder
            this.dispatchEvent(new CustomEvent('create-link', {
                detail: { source: sourceType.name, target: targetType.name },
                bubbles: true,
                composed: true,
            }));
        }
    }

    /* ── Search ────────────────────────────────────────────────────────── */

    protected _filterSearch<T extends Record<string, unknown>>(rows: T[]): T[] {
        if (!this.searchQuery) return rows;
        const q = this.searchQuery.toLowerCase();
        return rows.filter(r => Object.values(r).some(v => String(v ?? '').toLowerCase().includes(q)));
    }

    /* ── Detail Panel Handlers ─────────────────────────────────────────── */

    protected async _openTypeDetail(t: ObjectType) {
        this.detailTarget = { kind: 'type', data: t };
        this.detailOpen = true;
        this.detailPanelTab = 'overview';
        await this._loadTypeProperties(t.id);
        this._loadTypeActions(t.id);
        this._loadTypeFunctions(t.id);
    }

    protected async _openInstanceDetail(inst: ObjectInstance) {
        this.detailTarget = { kind: 'instance', data: inst };
        this.detailOpen = true;
    }

    protected _closeDetail() {
        this.detailOpen = false;
        this.detailTarget = null;
        this.detailProperties = [];
        this.detailPanelTab = 'overview';
        this.typeActions = [];
        this.typeFunctions = [];
    }

    protected _editType(t: ObjectType) {
        this._closeDetail();
        this.typeName = t.name;
        this.typeDescription = t.description || '';
        this.typeProperties = (t.properties || this.detailProperties).map(p => ({
            name: p.name,
            property_type: p.property_type,
            required: p.required,
            default_value: p.default_value != null ? String(p.default_value) : '',
            validation_regex: (p.validation_rules as any)?.regex || '',
            validation_min: (p.validation_rules as any)?.min != null ? String((p.validation_rules as any).min) : '',
            validation_max: (p.validation_rules as any)?.max != null ? String((p.validation_rules as any).max) : '',
        }));
        this.typeShowPreview = false;
        this.typeBuilderOpen = true;
    }

    /* ── Delete handler ────────────────────────────────────────────────── */

    protected async _deleteType(typeId: string, name: string) {
        if (!confirm(`Delete object type "${name}"? This cannot be undone.`)) return;
        try {
            await api.del(`/ontology/types/${typeId}`);
            this.types = this.types.filter(t => t.id !== typeId);
            this._closeDetail();
        } catch (err) {
            alert(`Failed to delete: ${err instanceof Error ? err.message : 'Unknown error'}`);
        }
    }

    protected async _deleteInstance(instanceId: string) {
        if (!confirm('Delete this object instance?')) return;
        try {
            await api.del(`/ontology/objects/${instanceId}`);
            this.objectInstances = this.objectInstances.filter(i => i.id !== instanceId);
            this._closeDetail();
        } catch (err) {
            alert(`Failed to delete: ${err instanceof Error ? err.message : 'Unknown error'}`);
        }
    }

    /* ── Edit Instance Modal ────────────────────────────────────────────── */

    protected _openEditInstance(inst: ObjectInstance) {
        this.editInstanceData = inst;
        this.editInstanceProps = {};
        for (const [k, v] of Object.entries(inst.properties || {})) {
            this.editInstanceProps[k] = typeof v === 'object' ? JSON.stringify(v) : String(v ?? '');
        }
        this.editInstanceOpen = true;
    }

    protected _closeEditInstance() {
        this.editInstanceOpen = false;
        this.editInstanceData = null;
        this.editInstanceProps = {};
    }

    protected _updateEditInstanceProp(key: string, value: string) {
        this.editInstanceProps = { ...this.editInstanceProps, [key]: value };
    }

    protected async _submitEditInstance() {
        if (!this.editInstanceData) return;
        this.editInstanceSubmitting = true;
        try {
            const properties: Record<string, unknown> = {};
            for (const [k, v] of Object.entries(this.editInstanceProps)) {
                try { properties[k] = JSON.parse(v); } catch { properties[k] = v; }
            }
            await api.put(`/ontology/objects/${this.editInstanceData.id}`, { properties });
            // Refresh instances
            await this._loadObjectInstances(this.editInstanceData.object_type);
            // Update detail if open
            const updated = this.objectInstances.find(i => i.id === this.editInstanceData?.id);
            if (updated && this.detailTarget?.kind === 'instance') {
                this.detailTarget = { kind: 'instance', data: updated };
            }
            this._closeEditInstance();
        } catch (err) {
            alert(`Failed to update instance: ${err instanceof Error ? err.message : 'Unknown error'}`);
        } finally { this.editInstanceSubmitting = false; }
    }

    /* ── CSV/JSON Export ───────────────────────────────────────────────── */

    private _exportJSON(data: unknown[], filename: string) {
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        a.click();
        URL.revokeObjectURL(a.href);
    }

    /* ── Filter Builder Methods ───────────────────────────────────────── */

    protected _addFilterCondition() {
        this.filterConditions = [...this.filterConditions, {
            id: crypto.randomUUID(),
            field: '',
            operator: '=',
            value: '',
        }];
    }

    protected _removeFilterCondition(id: string) {
        this.filterConditions = this.filterConditions.filter(c => c.id !== id);
    }

    protected _updateFilterCondition(id: string, key: keyof FilterCondition, value: string) {
        this.filterConditions = this.filterConditions.map(c =>
            c.id === id ? { ...c, [key]: value } : c
        );
    }

    protected _getFilterableProperties(): string[] {
        const props = new Set<string>();
        if (this.filterTargetType) {
            const type = this.types.find(t => t.id === this.filterTargetType);
            if (type?.properties) {
                type.properties.forEach(p => props.add(p.name));
            }
        }
        // Fallback: gather from existing instances
        if (props.size === 0) {
            this.objectInstances.forEach(inst => {
                Object.keys(inst.properties || {}).forEach(k => props.add(k));
            });
        }
        return [...props].sort();
    }

    protected async _applyFilter() {
        if (!this.filterConditions.length) return;
        this.filterLoading = true;
        try {
            const params = new URLSearchParams();
            if (this.filterTargetType) params.set('object_type_id', this.filterTargetType);
            params.set('limit', '500');
            const all = await api.get<ObjectInstance[]>(`/ontology/objects?${params}`);
            // Client-side filter (API may not support all operators)
            this.filterResults = all.filter(inst => {
                const checkFn = (c: FilterCondition): boolean => {
                    const val = inst.properties?.[c.field];
                    const strVal = String(val ?? '');
                    const strCmp = String(c.value ?? '');
                    switch (c.operator) {
                        case '=': return strVal === strCmp;
                        case '!=': return strVal !== strCmp;
                        case '>': return Number(val) > Number(c.value);
                        case '<': return Number(val) < Number(c.value);
                        case '>=': return Number(val) >= Number(c.value);
                        case '<=': return Number(val) <= Number(c.value);
                        case 'contains': return strVal.toLowerCase().includes(strCmp.toLowerCase());
                        case 'starts_with': return strVal.toLowerCase().startsWith(strCmp.toLowerCase());
                        case 'ends_with': return strVal.toLowerCase().endsWith(strCmp.toLowerCase());
                        default: return true;
                    }
                };
                return this.filterLogic === 'AND'
                    ? this.filterConditions.every(checkFn)
                    : this.filterConditions.some(checkFn);
            });
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silent empty list.
            this.filterResults = [];
            if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /ontology/objects', err);
        }
        finally { this.filterLoading = false; }
    }

    protected _clearFilter() {
        this.filterConditions = [];
        this.filterResults = [];
        this.filterTargetType = '';
    }

    /* ── Type Builder Methods ─────────────────────────────────────────── */

    protected _openTypeBuilder() {
        this.typeName = '';
        this.typeDescription = '';
        this.typeProperties = [];
        this.typeShowPreview = false;
        this.typeBuilderOpen = true;
    }

    protected _closeTypeBuilder() { this.typeBuilderOpen = false; }

    protected _addTypeProperty() {
        this.typeProperties = [...this.typeProperties, {
            name: '',
            property_type: 'string',
            required: false,
            default_value: '',
            validation_regex: '',
            validation_min: '',
            validation_max: '',
        }];
    }

    protected _removeTypeProperty(idx: number) {
        this.typeProperties = this.typeProperties.filter((_, i) => i !== idx);
    }

    protected _updateTypeProperty(idx: number, key: keyof TypePropertyForm, value: string | boolean) {
        this.typeProperties = this.typeProperties.map((p, i) => i === idx ? { ...p, [key]: value } : p);
    }

    protected _typeSchemaPreview(): string {
        const props = this.typeProperties.filter(p => p.name).map(p => {
            const def: Record<string, unknown> = {
                name: p.name,
                property_type: p.property_type,
                required: p.required,
            };
            if (p.default_value) def.default_value = p.default_value;
            const rules: Record<string, unknown> = {};
            if (p.validation_regex) rules.regex = p.validation_regex;
            if (p.validation_min) rules.min = Number(p.validation_min);
            if (p.validation_max) rules.max = Number(p.validation_max);
            if (Object.keys(rules).length > 0) def.validation_rules = rules;
            return def;
        });
        return JSON.stringify({ name: this.typeName, description: this.typeDescription, properties: props }, null, 2);
    }

    protected async _submitTypeBuilder() {
        if (!this.typeName.trim()) { alert('Type name is required'); return; }
        this.typeSubmitting = true;
        try {
            const properties = this.typeProperties.filter(p => p.name.trim()).map(p => {
                const prop: Record<string, unknown> = {
                    name: p.name,
                    property_type: p.property_type,
                    required: p.required,
                };
                if (p.default_value) prop.default_value = p.default_value;
                const rules: Record<string, unknown> = {};
                if (p.validation_regex) rules.regex = p.validation_regex;
                if (p.validation_min) rules.min = Number(p.validation_min);
                if (p.validation_max) rules.max = Number(p.validation_max);
                if (Object.keys(rules).length > 0) prop.validation_rules = rules;
                return prop;
            });
            await api.post('/ontology/types', { name: this.typeName, description: this.typeDescription, properties });
            this._closeTypeBuilder();
            await this._loadData();
        } catch (err) {
            alert(`Failed to create type: ${err instanceof Error ? err.message : 'Unknown error'}`);
        } finally { this.typeSubmitting = false; }
    }

    /* ── Action Builder Methods ───────────────────────────────────────── */

    protected _openActionBuilder() {
        this.actionName = '';
        this.actionDescription = '';
        this.actionTargetType = '';
        this.actionParams = [];
        this.actionRules = [];
        this.actionSideEffects = [];
        this.actionUndoable = false;
        this.actionUndoRules = [];
        this.actionBuilderOpen = true;
    }

    protected _closeActionBuilder() { this.actionBuilderOpen = false; }

    protected _addActionParam() {
        this.actionParams = [...this.actionParams, { name: '', param_type: 'string', required: false, default_value: '' }];
    }

    protected _removeActionParam(idx: number) {
        this.actionParams = this.actionParams.filter((_, i) => i !== idx);
    }

    protected _updateActionParam(idx: number, key: keyof ActionParamForm, value: string | boolean) {
        this.actionParams = this.actionParams.map((p, i) => i === idx ? { ...p, [key]: value } : p);
    }

    protected _addActionRule() {
        this.actionRules = [...this.actionRules, { rule_type: 'field_value', field: '', expected_value: '' }];
    }

    protected _removeActionRule(idx: number) {
        this.actionRules = this.actionRules.filter((_, i) => i !== idx);
    }

    protected _updateActionRule(idx: number, key: keyof ActionRuleForm, value: string) {
        this.actionRules = this.actionRules.map((r, i) => i === idx ? { ...r, [key]: value } : r);
    }

    protected _addActionSideEffect() {
        this.actionSideEffects = [...this.actionSideEffects, { effect_type: 'webhook', url: '', channel: '' }];
    }

    protected _removeActionSideEffect(idx: number) {
        this.actionSideEffects = this.actionSideEffects.filter((_, i) => i !== idx);
    }

    protected _updateActionSideEffect(idx: number, key: keyof SideEffectForm, value: string) {
        this.actionSideEffects = this.actionSideEffects.map((s, i) => i === idx ? { ...s, [key]: value } : s);
    }

    protected _addActionUndoRule() {
        this.actionUndoRules = [...this.actionUndoRules, { rule_type: 'field_revert', field: '' }];
    }

    protected _removeActionUndoRule(idx: number) {
        this.actionUndoRules = this.actionUndoRules.filter((_, i) => i !== idx);
    }

    protected _updateActionUndoRule(idx: number, key: keyof UndoRuleForm, value: string) {
        this.actionUndoRules = this.actionUndoRules.map((r, i) => i === idx ? { ...r, [key]: value } : r);
    }

    protected async _submitActionBuilder() {
        if (!this.actionName.trim()) { alert('Action name is required'); return; }
        this.actionSubmitting = true;
        try {
            const targetId = this.actionTargetType || undefined;
            const payload: Record<string, unknown> = {
                name: this.actionName,
                description: this.actionDescription,
                parameters: this.actionParams.filter(p => p.name).map(p => ({
                    name: p.name,
                    type: p.param_type,
                    required: p.required,
                    ...(p.default_value ? { default: p.default_value } : {}),
                })),
                rules: this.actionRules.filter(r => r.field).map(r => ({
                    type: r.rule_type,
                    field: r.field,
                    expected_value: r.expected_value,
                })),
                side_effects: this.actionSideEffects.filter(s => s.effect_type).map(s => ({
                    type: s.effect_type,
                    ...(s.url ? { url: s.url } : {}),
                    ...(s.channel ? { channel: s.channel } : {}),
                })),
                undoable: this.actionUndoable,
                undo_rules: this.actionUndoRules.filter(r => r.field).map(r => ({
                    type: r.rule_type,
                    field: r.field,
                })),
            };
            if (targetId) payload.target_object_type = targetId;
            await api.post('/ontology/actions', payload);
            this._closeActionBuilder();
            alert('Action type created successfully');
        } catch (err) {
            alert(`Failed to create action: ${err instanceof Error ? err.message : 'Unknown error'}`);
        } finally { this.actionSubmitting = false; }
    }

}
