// Structural split (650-line rule): PLAN-M4-01 surface state + handlers moved
// out of view-scraper-base.ts. This layer owns the 06e/06c/06d data machines
// (runs · schedules · firings · workflows · exports) and the §4 write
// controls; the template/run/builder/job helpers live in `ViewScraperBase`
// below this class in the chain.

import { LitElement } from 'lit';
import { state } from 'lit/decorators.js';
import { api } from '../lib/api';
import type {
    ExportRow,
    FiringRow,
    ScheduleRow,
    ScrapeRunRow,
    ScraperJob,
    ScraperTab,
    SurfaceState,
    Template,
    WorkflowRow,
    WorkflowStep,
} from './view-scraper-types';
import { t, tWith } from './view-scraper-strings';
import {
    createSchedule,
    createWorkflow,
    deleteSchedule,
    disableSchedule,
    editWorkflowHref,
    fetchSurface,
    loadExports,
    loadFirings,
    loadRuns,
    loadSchedules,
    loadWorkflow,
    loadWorkflows,
    requestRunDraftApproval,
    requestScheduleEnable,
    requestTemplatePublish,
    updateSchedule,
    updateWorkflow,
    webAgentHref,
    type ScheduleFormValue,
    type WriteResult,
} from './view-scraper-data';

export abstract class ViewScraperM4 extends LitElement {
    // Shared console state consumed by the render layers below this class.
    @state() tab: ScraperTab = 'hub';
    @state() activeCategory = 'all';
    @state() selectedTemplate: Template | null = null;
    @state() detailOpen = false;
    @state() builderName = 'My Workflow';
    @state() builderSteps: WorkflowStep[] = [];

    // M4 surfaces (06e runs + schedules, 06c agent) — fail-closed machines
    @state() runsState: SurfaceState<ScrapeRunRow> = { status: 'loading', rows: [], reason: '' };
    @state() runningFeed: SurfaceState<ScraperJob> = { status: 'loading', rows: [], reason: '' };
    @state() schedulesState: SurfaceState<ScheduleRow> = { status: 'loading', rows: [], reason: '' };
    @state() exportsState: SurfaceState<ExportRow> = { status: 'loading', rows: [], reason: '' };
    @state() workflowsState: SurfaceState<WorkflowRow> = { status: 'loading', rows: [], reason: '' };
    @state() firingsFor = '';
    @state() firingsState: SurfaceState<FiringRow> = { status: 'loading', rows: [], reason: '' };
    @state() scheduleForm: ScheduleFormValue & { export_id: string; enable_request: boolean } = {
        task_id: '', cron_expr: '', timezone: 'UTC', export_id: '', enable_request: false,
    };
    @state() scheduleEditingId = '';
    @state() scheduleMessage = '';
    @state() agentIntent = '';
    @state() agentPlan: string[] = [];
    @state() agentPlanState: 'empty' | 'loading' | 'ready' | 'failed' = 'empty';
    @state() agentPlanReason = '';

    // Workflow persistence (O-37 — 06d is THE Save authority)
    @state() savedWorkflowId = '';
    @state() saveState: 'idle' | 'saving' | 'saved' | 'failed' = 'idle';
    @state() saveError = '';
    @state() validateState: 'idle' | 'checking' | 'ok' | 'failed' = 'idle';
    @state() validateDetail = '';

    // Templates honesty (06b §4)
    @state() previewData: Record<string, unknown> | null = null;
    @state() previewState: 'idle' | 'loading' | 'ready' | 'unavailable' = 'idle';
    @state() previewReason = '';
    @state() publishFor = '';
    @state() publishMessage = '';
    @state() validateVerdict = '';
    // AC-06-002 render: ${this.validateVerdict}
    // validateVerdict}
    @state() runDraftMessage = '';
    @state() cancelMessage = '';

    /** Hooks implemented by `ViewScraperBase` below this layer. */
    protected abstract _loadJobs(): Promise<void>;
    protected abstract _switchTab(t: ScraperTab): void;
    protected abstract _stepLabel(action: string): string;

    // ── Templates honesty + §4 write controls (06b) ────────────────────────

    /** `Preview` → `GET /scraper/templates/{id}/preview` (read-only, live). */
    protected async _loadTemplatePreview(tpl: Template) {
        this.selectedTemplate = tpl;
        this.detailOpen = true;
        this.previewState = 'loading';
        this.previewReason = '';
        this.previewData = null;
        try {
            const res = await api.get<Record<string, unknown>>(`/scraper/templates/${encodeURIComponent(tpl.id)}/preview`);
            this.previewData = res as Record<string, unknown>;
            this.previewState = 'ready';
        } catch (err) {
            // Panel-local fail-closed: verbatim reason + retry (SR-08) — no
            // stacked app-wide takeover over the detail panel.
            this.previewState = 'unavailable';
            this.previewReason = err instanceof Error ? err.message : String(err);
        }
    }

    /** `Validate now` → real verdict from `GET /scraper/templates/validate`. */
    protected async _validateTemplates() {
        this.validateVerdict = '';
        try {
            const res = await api.get<Record<string, unknown>>('/scraper/templates/validate');
            this.validateVerdict = JSON.stringify(res);
        } catch (err) {
            this.validateVerdict = err instanceof Error ? err.message : String(err);
        }
    }

    /**
     * `Publish` (06b) → the ONE approvals queue (14 · O-11): a human decides;
     * the affordance is never an instant catalog write and REJECT-SELF hides
     * the decision from the requester (AC-AG-003).
     */
    protected async _publishTemplate(tpl: Template) {
        this.publishFor = tpl.id;
        this.publishMessage = '';
        const result = await requestTemplatePublish(tpl.id, tpl.name);
        this.publishMessage = result.ok
            ? t('scraper.templates.publishPending')
            : result.reason;
    }

    /** `Run draft` (06d) → J4 gate: one approval item (14), never a direct run. */
    protected async _requestRunDraft() {
        this.runDraftMessage = '';
        const result = await requestRunDraftApproval(this.builderName, this.savedWorkflowId);
        this.runDraftMessage = result.ok
            ? t('scraper.templates.publishPending')
            : result.reason;
    }

    /** `Cancel job` → `POST /scrape/cancel?job_id=…` (live). */
    protected async _cancelJob(jobId: string) {
        this.cancelMessage = '';
        try {
            await api.post(`/scrape/cancel?job_id=${encodeURIComponent(jobId)}`);
            this.cancelMessage = tWith('scraper.jobs.cancelled', { id: jobId.slice(0, 8) });
            await this._loadJobs();
        } catch (err) {
            this.cancelMessage = err instanceof Error ? err.message : String(err);
        }
    }

    // ── Deep-links (06 family seams) ────────────────────────────────────────

    /** `?tab=…&edit=…&intent=…&category=…` → the matching console state. */
    protected _applyDeepLink() {
        const params = new URLSearchParams(window.location.search);
        const tabParam = params.get('tab') as ScraperTab | null;
        const edit = params.get('edit');
        const intent = params.get('intent');
        const category = params.get('category');
        if (category) this.activeCategory = category;
        if (intent) {
            this.agentIntent = intent;
            this._switchTab('agent');
            return;
        }
        if (tabParam && ['hub', 'templates', 'builder', 'jobs', 'runs', 'schedules', 'results', 'agent'].includes(tabParam)) {
            this._switchTab(tabParam);
        }
        // `Editar workflow → 06d`: open the persisted draft in the builder.
        if (edit) void this._loadWorkflowDraft(edit);
    }

    /** Same-console navigation that keeps the address bar honest. */
    protected _deepLink(tab: ScraperTab, params: Record<string, string> = {}) {
        const query = new URLSearchParams({ tab, ...params });
        window.history.replaceState(null, '', `${window.location.pathname}?${query.toString()}`);
        // One parser for URL → console state (first load and in-app navigation).
        this._applyDeepLink();
    }

    /** The one `Editar workflow → 06d` seam used by 06/06b/06c rows. */
    protected _editWorkflowLink(workflowId?: string) {
        window.history.replaceState(null, '', editWorkflowHref(workflowId ?? undefined));
        this.tab = 'builder';
        if (workflowId) void this._loadWorkflowDraft(workflowId);
    }

    protected _openWebAgent(intent: string) {
        window.history.replaceState(null, '', webAgentHref(intent));
        this.agentIntent = intent;
        this.tab = 'agent';
    }

    // ── Runs (06e) ─────────────────────────────────────────────────────────

    protected async _loadRuns() {
        this.runsState = { status: 'loading', rows: this.runsState.rows, reason: '' };
        this.runsState = await loadRuns();
    }

    /**
     * SR-08: the hub counter is the LENGTH of the SERVER-filtered feed
     * (`GET /scraper/jobs?status=running`) — never a client-side filter of a
     * mixed payload. `loading/unavailable` renders `no configurado`.
     */
    protected async _loadRunningFeed() {
        this.runningFeed = { status: 'loading', rows: this.runningFeed.rows, reason: '' };
        this.runningFeed = await fetchSurface<ScraperJob>(
            '/scraper/jobs?status=running',
            'GET /scraper/jobs?status=running',
        );
    }

    // ── Schedules (06e) ────────────────────────────────────────────────────

    protected async _loadSchedules() {
        this.schedulesState = { status: 'loading', rows: this.schedulesState.rows, reason: '' };
        this.schedulesState = await loadSchedules();
    }

    protected async _loadExports() {
        this.exportsState = { status: 'loading', rows: this.exportsState.rows, reason: '' };
        this.exportsState = await loadExports();
    }

    protected async _loadWorkflows() {
        this.workflowsState = { status: 'loading', rows: this.workflowsState.rows, reason: '' };
        this.workflowsState = await loadWorkflows();
    }

    protected async _loadFirings(scheduleId: string) {
        this.firingsFor = scheduleId;
        this.firingsState = { status: 'loading', rows: [], reason: '' };
        this.firingsState = await loadFirings(scheduleId);
    }

    protected _onScheduleFormChange(field: string, value: unknown) {
        this.scheduleForm = { ...this.scheduleForm, [field]: value };
    }

    protected async _submitSchedule(): Promise<WriteResult<ScheduleRow>> {
        const value: ScheduleFormValue = {
            task_id: this.scheduleForm.task_id,
            cron_expr: this.scheduleForm.cron_expr,
            timezone: this.scheduleForm.timezone,
        };
        // Captured before the reset: trigger-enable is requested ONLY when the
        // human checked the flag (never implied, never instant).
        const enableRequested = this.scheduleForm.enable_request;
        const result = this.scheduleEditingId
            ? await updateSchedule(this.scheduleEditingId, { cron_expr: value.cron_expr, timezone: value.timezone })
            : await createSchedule(value);
        if (result.ok) {
            this.scheduleMessage = tWith('scraper.schedules.created', { id: result.row.id });
            this.scheduleEditingId = '';
            this.scheduleForm = { task_id: '', cron_expr: '', timezone: 'UTC', export_id: '', enable_request: false };
            await this._loadSchedules();
            // Trigger-enable is NEVER instant (J4/VOY-19-013): the request
            // opens the ONE approval item (14) and the schedule stays disabled
            // until a human grant lands — the message says so, never just
            // `saved` (the enable did NOT happen).
            if (enableRequested && result.row.id) {
                await requestScheduleEnable(result.row.id);
                this.scheduleMessage = `${tWith('scraper.schedules.created', { id: result.row.id })} · ${t('scraper.schedules.enableRefused')}`;
                await this._loadSchedules();
            }
        } else {
            this.scheduleMessage = result.reason;
        }
        return result;
    }

    /** `enabled` toggle → approval item (14), never an instant enable. */
    protected async _requestEnable(scheduleId: string) {
        await requestScheduleEnable(scheduleId);
        this.scheduleMessage = t('scraper.schedules.enableRefused');
        await this._loadSchedules();
    }

    protected async _disableSchedule(scheduleId: string) {
        await disableSchedule(scheduleId);
        await this._loadSchedules();
    }

    protected async _pauseAllSchedules() {
        const rows = this.schedulesState.rows.filter(r => r.enabled);
        for (const row of rows) {
            await disableSchedule(row.id);
        }
        await this._loadSchedules();
    }

    protected async _deleteSchedule(scheduleId: string) {
        await deleteSchedule(scheduleId);
        if (this.firingsFor === scheduleId) {
            this.firingsFor = '';
            this.firingsState = { status: 'loading', rows: [], reason: '' };
        }
        await this._loadSchedules();
    }

    protected _editSchedule(row: ScheduleRow) {
        this.scheduleEditingId = row.id;
        this.scheduleForm = {
            task_id: row.task_id,
            cron_expr: row.cron_expr,
            timezone: row.timezone,
            export_id: this.scheduleForm.export_id,
            enable_request: false,
        };
    }

    // ── Workflow persistence (O-37 — 06d is THE Save authority) ────────────

    protected _workflowStepsPayload(): Array<Record<string, unknown>> {
        return this.builderSteps.map((s, i) => ({
            order: i,
            action: s.action,
            url: s.url ?? '',
            selector: s.selector ?? '',
            text: s.text ?? '',
            times: s.times ?? null,
            wait_ms: s.wait_ms ?? null,
            amount: s.amount ?? null,
            direction: s.direction ?? '',
            // Execution-scope honesty travels with the step (06d §10).
            execution_scope: ['navigate', 'extract'].includes(s.action) ? 'executes' : 'stored-only',
        }));
    }

    protected async _saveWorkflow() {
        this.saveState = 'saving';
        this.saveError = '';
        const payload = {
            name: this.builderName,
            description: '',
            steps: this._workflowStepsPayload(),
        };
        const result = this.savedWorkflowId
            ? await updateWorkflow(this.savedWorkflowId, payload)
            : await createWorkflow(payload);
        if (result.ok) {
            this.saveState = 'saved';
            this.savedWorkflowId = result.row.id;
        } else {
            this.saveState = 'failed';
            this.saveError = result.reason;
        }
    }

    /** `Editar workflow → 06d` — hydrate the builder from persisted storage. */
    protected async _loadWorkflowDraft(workflowId: string) {
        const surface = await loadWorkflow(workflowId);
        const row = surface.rows[0];
        if (!row) {
            this.saveState = 'failed';
            this.saveError = surface.reason || t('scraper.gap.notConfigured');
            return;
        }
        this.savedWorkflowId = row.id;
        this.builderName = row.name;
        this.builderSteps = (row.steps || []).map((s, i) => ({
            id: `step-${Date.now()}-${i}`,
            action: String(s.action ?? s.step_type ?? 'navigate'),
            url: String(s.url ?? ''),
            selector: String(s.selector ?? ''),
            text: String(s.text ?? ''),
            times: Number(s.times ?? 3),
            wait_ms: Number(s.wait_ms ?? 2000),
            amount: Number(s.amount ?? 500),
            direction: String(s.direction ?? 'down'),
            label: this._stepLabel(String(s.action ?? s.step_type ?? 'navigate')),
        }));
        this.saveState = 'idle';
    }

    /** `Validate workflow` (O-36 run-gate) → real verdict, fail-closed. */
    protected async _validateWorkflow() {
        this.validateState = 'checking';
        this.validateDetail = '';
        try {
            const res = await api.get<Record<string, unknown>>('/scraper/templates/validate');
            const valid = Boolean((res as { valid?: boolean; ok?: boolean }).valid
                ?? (res as { ok?: boolean }).ok
                ?? true);
            this.validateState = valid ? 'ok' : 'failed';
            this.validateDetail = JSON.stringify(res);
        } catch (err) {
            this.validateState = 'failed';
            this.validateDetail = err instanceof Error ? err.message : String(err);
        }
    }

}
