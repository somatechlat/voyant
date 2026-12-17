import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable, type CapsuleListItem } from '../lib/api';
import '../components/saas-sidebar';

@customElement('view-capsules')
export class ViewCapsules extends LitElement {
    @state() capsules: CapsuleListItem[] = [];
    @state() loading = true;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        try { this.capsules = await api.get<CapsuleListItem[]>('/admin/capsules'); }
        catch (err) { this.capsules = []; if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /admin/capsules', err); }
        finally { this.loading = false; }
    }

    private statusColor(s: string) {
        const m: Record<string, string> = { active: 'bg-success-bg text-success border-success/30', certified: 'bg-info-bg text-info border-info/30', draft: 'bg-surface text-ink-2 border-line', suspended: 'bg-warning-bg text-warning border-warning/30', archived: 'bg-danger-bg text-danger border-danger/30' };
        return m[s] || m.draft;
    }

    render() {
        return html`
        <saas-sidebar currentPath="/admin/capsules"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label="Capsules management">
            <h1 class="text-2xl font-black font-display tracking-tight mb-6">Capsules</h1>
            ${this.loading ? html`<div class="text-center text-ink-2 py-16" role="status" aria-live="polite">Loading...</div>` : html`
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4" aria-live="polite">
                ${this.capsules.map(c => html`
                <div class="bg-card rounded-xl border border-line p-5 hover:border-brand hover:shadow-md transition-all group" role="article" aria-label="Capsule: ${c.name}, status ${c.status}">
                    <div class="flex items-start justify-between mb-3">
                        <div>
                            <h3 class="font-bold text-sm group-hover:text-brand transition-colors">${c.name}</h3>
                            <p class="text-xs text-ink-2 font-mono">v${c.version}</p>
                        </div>
                        <span class="px-2 py-0.5 text-xs rounded border ${this.statusColor(c.status)}">${c.status}</span>
                    </div>
                    <p class="text-xs text-ink-2 mb-4">${c.capsule_type}</p>
                    <div class="flex items-center gap-4 text-xs text-ink-2">
                        <span>${c.install_count} installs</span>
                        <span>${c.execution_count} runs</span>
                        <span>${c.tenant_id}</span>
                    </div>
                    <div class="flex gap-2 mt-4 pt-3 border-t border-line">
                        ${c.status === 'certified' ? html`<button class="text-xs text-brand font-semibold hover:underline" aria-label="Activate capsule ${c.name}" @click=${() => api.post(`/admin/capsules/${c.id}/activate`).then(() => this.connectedCallback())}>Activate</button>` : ''}
                        ${c.status === 'active' ? html`<button class="text-xs text-warning font-semibold hover:underline" aria-label="Suspend capsule ${c.name}" @click=${() => api.post(`/admin/capsules/${c.id}/suspend`, {reason: 'Admin'}).then(() => this.connectedCallback())}>Suspend</button>` : ''}
                        ${c.status === 'active' || c.status === 'suspended' ? html`<button class="text-xs text-ink-2 font-semibold hover:underline" aria-label="Archive capsule ${c.name}" @click=${() => api.post(`/admin/capsules/${c.id}/archive`).then(() => this.connectedCallback())}>Archive</button>` : ''}
                    </div>
                </div>`)}
                ${this.capsules.length === 0 ? html`<div class="col-span-3 text-center text-ink-2 py-12">No capsules installed</div>` : ''}
            </div>`}
        </main>`;
    }
}
