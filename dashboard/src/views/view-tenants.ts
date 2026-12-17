import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable, type TenantInfo } from '../lib/api';
import '../components/saas-sidebar';

@customElement('view-tenants')
export class ViewTenants extends LitElement {
    @state() tenants: TenantInfo[] = [];
    @state() loading = true;

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        try { this.tenants = await api.get<TenantInfo[]>('/admin/tenants'); }
        catch (err) {
            // AC-13-002 / AC-13-005: hard-denial state or `unavailable` card —
            // never a silent empty list. A 403 is already reported verbatim by
            // the api layer; every other failure surfaces `unavailable`.
            this.tenants = [];
            if (!(err instanceof ApiError && err.status === 403)) {
                reportUnavailable('GET /admin/tenants', err);
            }
        }
        finally { this.loading = false; }
    }

    render() {
        return html`
        <saas-sidebar currentPath="/admin/tenants"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label="Tenants management">
            <h1 class="text-2xl font-black font-display tracking-tight mb-6">Tenants</h1>
            ${this.loading ? html`<div class="text-center text-ink-2 py-16" role="status" aria-live="polite">Loading...</div>` : html`
            <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
                <table class="w-full text-sm" role="table" aria-label="Tenants list">
                    <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase tracking-wider">
                        <th class="px-5 py-3">Tenant ID</th><th class="px-5 py-3">Realm</th><th class="px-5 py-3">Jobs</th><th class="px-5 py-3">Sources</th><th class="px-5 py-3">Artifacts</th><th class="px-5 py-3">Last Activity</th>
                    </tr></thead>
                    <tbody>
                    ${this.tenants.map(t => html`
                        <tr class="border-b border-line hover:bg-card-hover">
                            <td class="px-5 py-3 font-semibold">${t.tenant_id}</td>
                            <td class="px-5 py-3 text-ink-2">${t.realm}</td>
                            <td class="px-5 py-3">${t.job_count}</td>
                            <td class="px-5 py-3">${t.source_count}</td>
                            <td class="px-5 py-3">${t.artifact_count}</td>
                            <td class="px-5 py-3 text-ink-2 text-xs">${t.last_activity ? new Date(t.last_activity).toLocaleString() : '—'}</td>
                        </tr>`)}
                    </tbody>
                </table>
                ${this.tenants.length === 0 ? html`<div class="text-center text-ink-2 py-12">No tenants found</div>` : ''}
            </div>`}
        </main>`;
    }
}
