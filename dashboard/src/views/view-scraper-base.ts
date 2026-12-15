// Structural split (650-line rule): members moved verbatim from view-scraper.ts.

import { LitElement } from 'lit';
import { state } from 'lit/decorators.js';
import { api } from '../lib/api';
import type { AuditStep, Category, DetectedElement, ScraperJob, Template, WorkflowStep } from './view-scraper-types';

export class ViewScraperBase extends LitElement {
    // Tab state
    @state() tab: 'templates' | 'builder' | 'jobs' | 'results' = 'templates';

    // Templates tab
    @state() templates: Template[] = [];
    @state() categories: Category[] = [];
    @state() loading = true;
    @state() selectedTemplate: Template | null = null;
    @state() detailOpen = false;
    @state() activeCategory = 'all';
    @state() searchQuery = '';
    @state() searchLoading = false;

    // Run state
    @state() paramValues: Record<string, string> = {};
    @state() running = false;
    @state() runResult: Record<string, unknown> | null = null;
    @state() runError = '';
    @state() auditSteps: AuditStep[] = [];
    @state() auditFeed: string[] = [];
    @state() jobId = '';
    @state() pollTimer = 0;

    // Builder tab
    @state() builderSteps: WorkflowStep[] = [];
    @state() selectedStepIndex = -1;
    @state() browserUrl = '';
    @state() showBrowser = false;
    @state() builderName = 'My Workflow';
    @state() workflowJson = '';

    // Jobs tab
    @state() jobs: ScraperJob[] = [];
    @state() jobsLoading = false;
    @state() jobsFilter = '';

    // Results tab
    @state() selectedJobResults: Record<string, unknown> | null = null;
    @state() selectedJobId = '';
    @state() resultsLoading = false;

    private _searchDebounce = 0;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        try {
            const [tplRes, catRes] = await Promise.all([
                api.get('/scraper/templates').catch(() => []),
                api.get('/scraper/templates/categories').catch(() => []),
            ]);
            this.templates = (tplRes as Template[]) || [];
            this.categories = (catRes as Category[]) || [];
        } catch { /* empty */ }
        finally { this.loading = false; }
    }

    disconnectedCallback() {
        if (this.pollTimer) clearInterval(this.pollTimer);
        super.disconnectedCallback();
    }

    // ── Template Helpers ────────────────────────────────────────────────────

    protected _filteredTemplates() {
        let result = this.templates;
        if (this.activeCategory !== 'all') {
            result = result.filter(t => t.category === this.activeCategory);
        }
        if (this.searchQuery.trim()) {
            const q = this.searchQuery.toLowerCase();
            result = result.filter(t =>
                t.name.toLowerCase().includes(q) ||
                t.description.toLowerCase().includes(q) ||
                t.site_pattern.toLowerCase().includes(q)
            );
        }
        return result;
    }

    protected _onSearch(e: Event) {
        const val = (e.target as HTMLInputElement).value;
        this.searchQuery = val;
        clearTimeout(this._searchDebounce);
        if (val.trim().length >= 2) {
            this._searchDebounce = window.setTimeout(async () => {
                this.searchLoading = true;
                try {
                    const res = await api.get(`/scraper/templates/search?q=${encodeURIComponent(val)}`);
                    if (Array.isArray(res) && res.length > 0) {
                        this.templates = res as Template[];
                    }
                } catch { /* ignore */ }
                finally { this.searchLoading = false; }
            }, 400);
        } else if (val.trim().length === 0) {
            // Reload all
            this._searchDebounce = window.setTimeout(async () => {
                try {
                    const res = await api.get('/scraper/templates');
                    this.templates = (res as Template[]) || [];
                } catch { /* ignore */ }
            }, 300);
        }
    }

    // ── Run Template ────────────────────────────────────────────────────────

    protected async _runTemplate() {
        if (!this.selectedTemplate) return;
        this.running = true;
        this.runResult = null;
        this.runError = '';
        this.auditSteps = [];
        this.auditFeed = [];
        this.jobId = '';

        try {
            const res = await api.post(`/scraper/templates/${this.selectedTemplate.id}/run`, {
                parameters: this.paramValues,
            });
            this.runResult = res as Record<string, unknown>;
            this.jobId = String((res as Record<string, unknown>).job_id || '');
            if (this.jobId) {
                this._startPolling();
            }
        } catch (err: unknown) {
            this.runError = (err as Error).message || 'Run failed';
            this.running = false;
        }
    }

    private _startPolling() {
        let attempts = 0;
        this.pollTimer = window.setInterval(async () => {
            attempts++;
            try {
                const audit = await api.get(`/scraper/jobs/${this.jobId}/audit`).catch(() => null);
                if (audit && (audit as Record<string, unknown>).steps) {
                    this.auditSteps = (audit as Record<string, unknown>).steps as AuditStep[];
                }
                const live = await api.get(`/scraper/jobs/${this.jobId}/audit/live`).catch(() => null);
                if (live && (live as Record<string, unknown>).feed) {
                    this.auditFeed = (live as Record<string, unknown>).feed as string[];
                }
                if (this.runResult?.status === 'succeeded' || this.runResult?.status === 'failed' || attempts > 30) {
                    clearInterval(this.pollTimer);
                    this.running = false;
                    try {
                        const resultData = await api.get(`/scrape/status/${this.jobId}`);
                        this.runResult = { ...this.runResult, ...(resultData as Record<string, unknown>) };
                    } catch { /* ok */ }
                }
            } catch { /* polling ok to fail */ }
        }, 2000);
    }

    protected _openTemplate(t: Template) {
        this.selectedTemplate = t;
        this.paramValues = {};
        this.runResult = null;
        this.runError = '';
        this.auditSteps = [];
        this.auditFeed = [];
        this.detailOpen = true;
    }

    // ── Builder Helpers ─────────────────────────────────────────────────────

    protected _addStep(action: string) {
        const step: WorkflowStep = {
            id: `step-${Date.now()}`,
            action,
            url: '',
            selector: '',
            text: '',
            times: 3,
            wait_ms: 2000,
            amount: 500,
            direction: 'down',
            label: this._stepLabel(action),
        };
        this.builderSteps = [...this.builderSteps, step];
        this.selectedStepIndex = this.builderSteps.length - 1;
    }

    protected _removeStep(index: number) {
        this.builderSteps = this.builderSteps.filter((_, i) => i !== index);
        if (this.selectedStepIndex >= this.builderSteps.length) {
            this.selectedStepIndex = this.builderSteps.length - 1;
        }
    }

    protected _moveStep(index: number, direction: -1 | 1) {
        const newIndex = index + direction;
        if (newIndex < 0 || newIndex >= this.builderSteps.length) return;
        const arr = [...this.builderSteps];
        [arr[index], arr[newIndex]] = [arr[newIndex], arr[index]];
        this.builderSteps = arr;
        this.selectedStepIndex = newIndex;
    }

    protected _updateStep(index: number, field: string, value: unknown) {
        const arr = [...this.builderSteps];
        arr[index] = { ...arr[index], [field]: value };
        this.builderSteps = arr;
    }

    protected _exportWorkflow() {
        const json = JSON.stringify({
            name: this.builderName,
            workflow: this.builderSteps.map(s => {
                const clean: Record<string, unknown> = { action: s.action };
                if (s.url) clean.url = s.url;
                if (s.selector) clean.selector = s.selector;
                if (s.text) clean.text = s.text;
                if (s.times !== undefined && s.action === 'scroll') clean.times = s.times;
                if (s.wait_ms !== undefined && s.action === 'wait') clean.wait_ms = s.wait_ms;
                if (s.amount !== undefined && s.action === 'scroll') clean.amount = s.amount;
                if (s.direction && s.action === 'scroll') clean.direction = s.direction;
                return clean;
            }),
        }, null, 2);
        this.workflowJson = json;
        // Copy to clipboard
        navigator.clipboard.writeText(json).catch(() => {});
    }

    protected _importWorkflow() {
        try {
            const data = JSON.parse(this.workflowJson);
            if (data.name) this.builderName = data.name;
            if (Array.isArray(data.workflow)) {
                this.builderSteps = data.workflow.map((s: Record<string, unknown>, i: number) => ({
                    id: `step-${Date.now()}-${i}`,
                    action: String(s.action || 'navigate'),
                    url: String(s.url || ''),
                    selector: String(s.selector || ''),
                    text: String(s.text || ''),
                    times: Number(s.times || 3),
                    wait_ms: Number(s.wait_ms || 2000),
                    amount: Number(s.amount || 500),
                    direction: String(s.direction || 'down'),
                    label: this._stepLabel(String(s.action || 'navigate')),
                }));
            }
        } catch { /* invalid json */ }
    }

    protected _loadFromTemplate(t: Template) {
        this.builderName = `${t.name} (copy)`;
        this.builderSteps = (t.workflow || []).map((s, i) => ({
            id: `step-${Date.now()}-${i}`,
            action: String(s.action || 'navigate'),
            url: String(s.url || ''),
            selector: String(s.selector || ''),
            text: String(s.text || ''),
            times: Number(s.times || 3),
            wait_ms: Number(s.wait_ms || 2000),
            amount: Number(s.amount || 500),
            direction: String(s.direction || 'down'),
            label: this._stepLabel(String(s.action || 'navigate')),
        }));
        this.tab = 'builder';
    }

    protected _onBrowserElementClick(e: CustomEvent) {
        const el = e.detail as DetectedElement;
        if (this.selectedStepIndex >= 0 && this.selectedStepIndex < this.builderSteps.length) {
            const step = this.builderSteps[this.selectedStepIndex];
            if (step.action === 'click' || step.action === 'extract' || step.action === 'enter_text' || step.action === 'hover') {
                this._updateStep(this.selectedStepIndex, 'selector', el.selector);
            }
        }
    }

    // ── Jobs Helpers ────────────────────────────────────────────────────────

    protected async _loadJobs() {
        this.jobsLoading = true;
        try {
            const url = this.jobsFilter
                ? `/scraper/jobs?status=${this.jobsFilter}`
                : '/scraper/jobs';
            const res = await api.get(url);
            this.jobs = (res as ScraperJob[]) || [];
        } catch { this.jobs = []; }
        finally { this.jobsLoading = false; }
    }

    protected async _loadJobResults(jobId: string) {
        this.resultsLoading = true;
        this.selectedJobId = jobId;
        try {
            const res = await api.get(`/scraper/jobs/${jobId}/results`);
            this.selectedJobResults = res as Record<string, unknown>;
        } catch { this.selectedJobResults = null; }
        finally { this.resultsLoading = false; }
    }

    protected _exportResults(format: 'json' | 'csv') {
        if (!this.selectedJobResults) return;
        const data = this.selectedJobResults;
        let blob: Blob;
        let filename: string;

        if (format === 'json') {
            blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            filename = `scraper-results-${this.selectedJobId.slice(0, 8)}.json`;
        } else {
            // CSV: flatten results into rows
            const results = (data as Record<string, unknown>).results as Record<string, unknown> || {};
            const rows: string[][] = [['field', 'value']];
            for (const [key, val] of Object.entries(results)) {
                rows.push([key, typeof val === 'object' ? JSON.stringify(val) : String(val ?? '')]);
            }
            const csv = rows.map(r => r.map(c => `"${c.replace(/"/g, '""')}"`).join(',')).join('\n');
            blob = new Blob([csv], { type: 'text/csv' });
            filename = `scraper-results-${this.selectedJobId.slice(0, 8)}.csv`;
        }

        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        URL.revokeObjectURL(url);
    }

    // ── Render Helpers ──────────────────────────────────────────────────────

    protected _statusColor(status: string): string {
        if (status === 'succeeded') return '#22C55E';
        if (status === 'failed') return '#EF4444';
        if (status === 'running') return '#3B82F6';
        if (status === 'queued') return '#F59E0B';
        return '#9CA3AF';
    }

    protected _actionIcon(action: string): string {
        const icons: Record<string, string> = {
            navigate: '🌐', fetch: '🌐', scroll: '📜', click: '🖱️',
            wait: '⏳', extract: '📊', enter_text: '⌨️', hover: '👆',
            capture_html: '📄', close_popup: '❌', paginate: '📄',
            login: '🔐', screenshot: '📸', condition: '🔀', loop: '🔄',
        };
        return icons[action] || '⚡';
    }

    protected _stepLabel(action: string): string {
        const labels: Record<string, string> = {
            navigate: 'Navigate', click: 'Click', scroll: 'Scroll',
            wait: 'Wait', extract: 'Extract', enter_text: 'Enter Text',
            hover: 'Hover', paginate: 'Paginate', login: 'Login',
            screenshot: 'Screenshot', condition: 'Condition', loop: 'Loop',
        };
        return labels[action] || action;
    }

    protected _formatBytes(bytes: number): string {
        if (!bytes) return '0 B';
        if (bytes < 1024) return `${bytes} B`;
        if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
        return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    }

    protected _formatDate(iso: string): string {
        if (!iso) return '—';
        try {
            return new Date(iso).toLocaleString();
        } catch { return iso; }
    }

    // ── Tab switch with data loading ────────────────────────────────────────

    protected _switchTab(t: 'templates' | 'builder' | 'jobs' | 'results') {
        this.tab = t;
        if (t === 'jobs' && this.jobs.length === 0) {
            this._loadJobs();
        }
    }

}
