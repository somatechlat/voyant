import { LitElement, html } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api, ApiError, reportUnavailable } from '../lib/api';
import { t as vt, tWith as vtWith } from './view-workspaces-strings';
import '../components/saas-sidebar';

/* ── Types ─────────────────────────────────────────────────────────────────── */

interface Workspace {
    id: string;
    name: string;
    description: string;
    owner_id: string;
    is_public: boolean;
    tags: string[];
    tenant_id: string;
    created_at: string;
    updated_at: string;
}

interface WorkspaceMember {
    id: string;
    workspace_id: string;
    user_id: string;
    role: string;
    joined_at: string;
}

interface WorkspaceAsset {
    id: string;
    workspace_id: string;
    asset_type: string;
    asset_id: string;
    shared_by: string;
    shared_at: string;
}

interface Comment {
    id: string;
    workspace_id: string | null;
    asset_type: string;
    asset_id: string;
    content: string;
    parent_comment_id: string | null;
    mentions: string[];
    created_by: string;
    tenant_id: string;
    created_at: string;
    updated_at: string;
}

interface ActivityItem {
    action: string;
    actor: string;
    resource_type: string;
    resource_id: string;
    timestamp: string;
    details: Record<string, unknown>;
}

/* ── Constants ─────────────────────────────────────────────────────────────── */

const ASSET_TYPE_ICONS: Record<string, string> = {
    dashboard: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>',
    dataset: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>',
    pipeline: '<circle cx="12" cy="12" r="2"/><path d="M12 2v4m0 12v4m-7.07-3.93l2.83-2.83m8.48-8.48l2.83-2.83M2 12h4m12 0h4M4.93 4.93l2.83 2.83m8.48 8.48l2.83 2.83"/>',
    model: '<path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>',
    query: '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
};

const ROLE_COLORS: Record<string, string> = {
    owner: 'bg-viz-7/10 text-viz-7 border-viz-7/30',
    admin: 'bg-viz-8/10 text-viz-8 border-viz-8/30',
    member: 'bg-viz-11/10 text-viz-11 border-viz-11/30',
    viewer: 'bg-surface text-ink-2 border-line',
};

/* ── Component ─────────────────────────────────────────────────────────────── */

@customElement('view-workspaces')
export class ViewWorkspaces extends LitElement {
    @state() workspaces: Workspace[] = [];
    @state() loading = true;

    // Create modal
    @state() showCreate = false;
    @state() createName = '';
    @state() createDescription = '';
    @state() createIsPublic = false;
    @state() creating = false;

    // Detail panel
    @state() selectedWs: Workspace | null = null;
    @state() detailTab: 'overview' | 'members' | 'assets' | 'comments' | 'activity' = 'overview';
    @state() members: WorkspaceMember[] = [];
    @state() assets: WorkspaceAsset[] = [];
    @state() comments: Comment[] = [];
    @state() activity: ActivityItem[] = [];
    @state() detailLoading = false;

    // Add member form
    @state() newMemberId = '';
    @state() newMemberRole = 'member';

    // Comment form
    @state() commentText = '';

    // Toast
    @state() toast = '';

    createRenderRoot() { return this; }

    async connectedCallback() {
        super.connectedCallback();
        await this.loadWorkspaces();
    }

    /* ── Data loading ──────────────────────────────────────────────────────── */

    async loadWorkspaces() {
        this.loading = true;
        try {
            this.workspaces = await api.get<Workspace[]>('/workspaces?limit=100');
        } catch (err) { this.workspaces = []; if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /workspaces', err); }
        finally { this.loading = false; }
    }

    async openDetail(ws: Workspace) {
        this.selectedWs = ws;
        this.detailTab = 'overview';
        await this.loadDetailData();
    }

    async loadDetailData() {
        if (!this.selectedWs) return;
        this.detailLoading = true;
        const wsId = this.selectedWs.id;
        try {
            const [members, assets, comments, activity] = await Promise.all([
                api.get<WorkspaceMember[]>(`/workspaces/${wsId}/members`).catch((err: unknown) => {
                    // AC-13-002/005: fetch failure → `unavailable`, never a silent empty list.
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /workspaces/:id/members', err);
                    return [] as WorkspaceMember[];
                }),
                api.get<WorkspaceAsset[]>(`/workspaces/${wsId}/assets`).catch((err: unknown) => {
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /workspaces/:id/assets', err);
                    return [] as WorkspaceAsset[];
                }),
                api.get<Comment[]>(`/workspaces/${wsId}/comments`).catch((err: unknown) => {
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /workspaces/:id/comments', err);
                    return [] as Comment[];
                }),
                api.get<ActivityItem[]>(`/workspaces/${wsId}/activity`).catch((err: unknown) => {
                    if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET /workspaces/:id/activity', err);
                    return [] as ActivityItem[];
                }),
            ]);
            this.members = members;
            this.assets = assets;
            this.comments = comments;
            this.activity = activity;
        } finally { this.detailLoading = false; }
    }

    /* ── Actions ───────────────────────────────────────────────────────────── */

    async createWorkspace() {
        if (!this.createName.trim()) return;
        this.creating = true;
        try {
            await api.post('/workspaces', {
                name: this.createName,
                description: this.createDescription,
                is_public: this.createIsPublic,
            });
            this.showCreate = false;
            this.createName = '';
            this.createDescription = '';
            this.createIsPublic = false;
            this.showToast(vt('ws.toast.created'));
            await this.loadWorkspaces();
        } catch { this.showToast(vt('ws.toast.createFailed')); }
        finally { this.creating = false; }
    }

    async deleteWorkspace(wsId: string) {
        if (!confirm(vt('ws.confirm.delete'))) return;
        try {
            await api.del(`/workspaces/${wsId}`);
            this.selectedWs = null;
            this.showToast(vt('ws.toast.deleted'));
            await this.loadWorkspaces();
        } catch { this.showToast(vt('ws.toast.deleteFailed')); }
    }

    async addMember() {
        if (!this.selectedWs || !this.newMemberId.trim()) return;
        try {
            await api.post(`/workspaces/${this.selectedWs.id}/members`, {
                user_id: this.newMemberId,
                role: this.newMemberRole,
            });
            this.newMemberId = '';
            this.showToast(vt('ws.toast.memberAdded'));
            await this.loadDetailData();
        } catch { this.showToast(vt('ws.toast.memberAddFailed')); }
    }

    async removeMember(userId: string) {
        if (!this.selectedWs) return;
        if (!confirm(vtWith('ws.confirm.removeMember', { userId }))) return;
        try {
            await api.del(`/workspaces/${this.selectedWs.id}/members/${userId}`);
            this.showToast(vt('ws.toast.memberRemoved'));
            await this.loadDetailData();
        } catch { this.showToast(vt('ws.toast.memberRemoveFailed')); }
    }

    async postComment() {
        if (!this.selectedWs || !this.commentText.trim()) return;
        try {
            await api.post(`/workspaces/${this.selectedWs.id}/comments`, {
                content: this.commentText,
            });
            this.commentText = '';
            await this.loadDetailData();
        } catch { this.showToast(vt('ws.toast.commentFailed')); }
    }

    /* ── Helpers ───────────────────────────────────────────────────────────── */

    private showToast(msg: string) {
        this.toast = msg;
        setTimeout(() => { this.toast = ''; }, 3000);
    }

    private relativeTime(iso: string): string {
        const diff = Date.now() - new Date(iso).getTime();
        const mins = Math.floor(diff / 60000);
        if (mins < 1) return vt('ws.rel.now');
        if (mins < 60) return vtWith('ws.rel.minutes', { n: mins });
        const hrs = Math.floor(mins / 60);
        if (hrs < 24) return vtWith('ws.rel.hours', { n: hrs });
        const days = Math.floor(hrs / 24);
        return vtWith('ws.rel.days', { n: days });
    }

    private activityIcon(action: string) {
        if (action === 'member.joined') return '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="19" y1="8" x2="19" y2="14"/><line x1="22" y1="11" x2="16" y2="11"/>';
        if (action === 'asset.shared') return '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/>';
        return '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>';
    }

    /* ── Render ────────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/workspaces"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface p-8" role="main" aria-label=${vt('ws.landmark')}>
            <!-- Header -->
            <div class="flex items-center justify-between mb-6">
                <div>
                    <h1 class="text-2xl font-black font-display tracking-tight">${vt('ws.title')}</h1>
                    <p class="text-sm text-ink-2 mt-1">${vt('ws.subtitle')}</p>
                </div>
                <button class="px-4 py-1.5 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                    aria-label=${vt('ws.create.aria')} @click=${() => { this.showCreate = true; }}>
                    ${vt('ws.create.button')}
                </button>
            </div>

            ${this.loading ? html`<div class="text-center text-ink-2 py-16" role="status" aria-live="polite">${vt('ws.loading')}</div>` : html`
            <!-- Workspace Grid -->
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4" aria-live="polite">
                ${this.workspaces.length === 0 ? html`
                <div class="col-span-3 text-center text-ink-2 py-12">${vt('ws.empty')}</div>` : ''}
                ${this.workspaces.map(ws => html`
                <div class="bg-card rounded-xl border border-line p-5 hover:border-brand hover:shadow-md transition-all group cursor-pointer"
                    role="article" tabindex="0" aria-label="${vtWith('ws.card.aria', { name: ws.name })}"
                    @click=${() => this.openDetail(ws)}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.openDetail(ws); } }}>
                    <div class="flex items-start justify-between mb-3">
                        <div class="min-w-0 flex-1">
                            <h3 class="font-bold text-sm group-hover:text-brand transition-colors truncate">${ws.name}</h3>
                            <p class="text-xs text-ink-2 truncate mt-0.5">${ws.description || vt('ws.noDescription')}</p>
                        </div>
                        <span class="flex-shrink-0 ml-2 px-2 py-0.5 text-xs rounded border ${ws.is_public ? 'bg-success-bg text-success border-success/30' : 'bg-surface text-ink-2 border-line'}">
                            ${ws.is_public ? vt('ws.public') : vt('ws.private')}
                        </span>
                    </div>
                    ${ws.tags.length > 0 ? html`
                    <div class="flex flex-wrap gap-1 mb-3">
                        ${ws.tags.map(t => html`<span class="px-1.5 py-0.5 text-[10px] rounded bg-surface text-ink-2">${t}</span>`)}
                    </div>` : ''}
                    <div class="flex items-center gap-4 text-xs text-ink-2 pt-3 border-t border-line">
                        <span>${vtWith('ws.card.owner', { owner: ws.owner_id })}</span>
                        <span>${this.relativeTime(ws.created_at)}</span>
                    </div>
                </div>`)}
            </div>`}

            <!-- Detail Slide-in Panel -->
            ${this.selectedWs ? this.renderDetailPanel() : ''}

            <!-- Create Modal -->
            ${this.showCreate ? this.renderCreateModal() : ''}

            <!-- Toast -->
            ${this.toast ? html`
            <div class="fixed bottom-6 right-6 px-4 py-3 rounded-xl shadow-lg text-sm font-semibold bg-success text-on-brand" style="z-index:var(--vy-zindex-toast)">
                ${this.toast}
            </div>` : ''}
        </main>`;
    }

    /* ── Create Modal ──────────────────────────────────────────────────────── */

    private renderCreateModal() {
        return html`
        <div class="fixed inset-0 flex items-center justify-center" style="z-index:var(--vy-zindex-modal)" role="dialog" aria-modal="true" aria-label=${vt('ws.modal.aria')}
            @keydown=${(e: KeyboardEvent) => { if (e.key === 'Escape') this.showCreate = false; }}>
            <div class="absolute inset-0 bg-ink-default/30" @click=${() => { this.showCreate = false; }}></div>
            <div class="relative w-full max-w-lg bg-card rounded-2xl shadow-2xl overflow-hidden" tabindex="-1">
                <div class="flex items-center justify-between px-6 py-4 border-b border-line">
                    <h2 class="text-lg font-bold">${vt('ws.modal.title')}</h2>
                    <button class="text-ink-2 hover:text-ink text-xl" aria-label=${vt('ws.modal.close')} @click=${() => { this.showCreate = false; }}>✕</button>
                </div>
                <div class="p-6 space-y-4">
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">${vt('ws.modal.name')}</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            placeholder=${vt('ws.modal.namePlaceholder')} .value=${this.createName}
                            @input=${(e: Event) => { this.createName = (e.target as HTMLInputElement).value; }} />
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">${vt('ws.description')}</label>
                        <textarea class="w-full px-3 py-2 text-sm border border-line rounded-lg h-20 resize-none"
                            placeholder=${vt('ws.modal.descriptionPlaceholder')}
                            .value=${this.createDescription}
                            @input=${(e: Event) => { this.createDescription = (e.target as HTMLTextAreaElement).value; }}></textarea>
                    </div>
                    <div class="flex items-center gap-3">
                        <label class="text-xs font-medium text-ink-2">${vt('ws.modal.visibility')}</label>
                        <button class="relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${this.createIsPublic ? 'bg-brand' : 'bg-line'}"
                            role="switch" aria-checked=${this.createIsPublic} aria-label=${vt('ws.modal.togglePublicAria')}
                            @click=${() => { this.createIsPublic = !this.createIsPublic; }}>
                            <span class="inline-block h-3.5 w-3.5 transform rounded-full bg-card transition-transform ${this.createIsPublic ? 'translate-x-4.5' : 'translate-x-0.5'}"></span>
                        </button>
                        <span class="text-xs text-ink-2">${this.createIsPublic ? vt('ws.modal.publicNote') : vt('ws.modal.privateNote')}</span>
                    </div>
                </div>
                <div class="flex justify-end gap-2 px-6 py-4 border-t border-line bg-surface">
                    <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        @click=${() => { this.showCreate = false; }}>${vt('ws.cancel')}</button>
                    <button class="px-4 py-2 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors ${this.creating || !this.createName.trim() ? 'opacity-50 pointer-events-none' : ''}"
                        @click=${() => this.createWorkspace()}>
                        ${this.creating ? vt('ws.modal.creating') : vt('ws.modal.create')}
                    </button>
                </div>
            </div>
        </div>`;
    }

    /* ── Detail Panel ──────────────────────────────────────────────────────── */

    private renderDetailPanel() {
        const ws = this.selectedWs!;
        return html`
        <div class="fixed inset-0 flex justify-end" style="z-index:var(--vy-zindex-overlay)" role="dialog" aria-modal="true" aria-label="${vtWith('ws.detail.aria', { name: ws.name })}">
            <div class="absolute inset-0 bg-ink-default/20" @click=${() => { this.selectedWs = null; }}></div>
            <div class="relative w-full max-w-2xl bg-card shadow-2xl flex flex-col overflow-hidden">
                <!-- Panel Header -->
                <div class="flex items-center justify-between px-6 py-4 border-b border-line">
                    <div>
                        <h2 class="text-lg font-bold">${ws.name}</h2>
                        <p class="text-xs text-ink-2">${vtWith(ws.is_public ? 'ws.detail.metaPublic' : 'ws.detail.metaPrivate', { owner: ws.owner_id })}</p>
                    </div>
                    <div class="flex gap-2">
                        <button class="text-xs text-danger hover:underline" @click=${() => this.deleteWorkspace(ws.id)}>${vt('ws.detail.delete')}</button>
                        <button class="text-ink-2 hover:text-ink text-xl" aria-label=${vt('ws.detail.closePanel')} @click=${() => { this.selectedWs = null; }}>✕</button>
                    </div>
                </div>

                <!-- Detail Tabs -->
                <div class="flex gap-1 px-6 pt-3 border-b border-line" role="tablist">
                    ${(['overview', 'members', 'assets', 'comments', 'activity'] as const).map(t => html`
                    <button class="px-3 py-2 text-xs font-semibold rounded-t-md transition-colors ${this.detailTab === t ? 'bg-surface text-brand border-b-2 border-brand' : 'text-ink-2 hover:text-ink'}"
                        role="tab" aria-selected=${this.detailTab === t}
                        @click=${() => { this.detailTab = t; }}>
                        ${vt('ws.tab.' + t)}
                    </button>`)}
                </div>

                <!-- Panel Content -->
                <div class="flex-1 overflow-y-auto p-6">
                    ${this.detailLoading ? html`<div class="text-center text-ink-2 py-8">${vt('ws.loading')}</div>` : ''}
                    ${!this.detailLoading && this.detailTab === 'overview' ? this.renderOverviewTab(ws) : ''}
                    ${!this.detailLoading && this.detailTab === 'members' ? this.renderMembersTab() : ''}
                    ${!this.detailLoading && this.detailTab === 'assets' ? this.renderAssetsTab() : ''}
                    ${!this.detailLoading && this.detailTab === 'comments' ? this.renderCommentsTab() : ''}
                    ${!this.detailLoading && this.detailTab === 'activity' ? this.renderActivityTab() : ''}
                </div>
            </div>
        </div>`;
    }

    private renderOverviewTab(ws: Workspace) {
        return html`
        <div class="space-y-4">
            <div>
                <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('ws.description')}</div>
                <div class="text-sm text-ink">${ws.description || vt('ws.detail.noDescription')}</div>
            </div>
            <div class="grid grid-cols-2 gap-4">
                <div>
                    <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('ws.owner')}</div>
                    <div class="text-sm font-mono">${ws.owner_id}</div>
                </div>
                <div>
                    <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('ws.visibility')}</div>
                    <span class="px-2 py-0.5 text-xs rounded border ${ws.is_public ? 'bg-success-bg text-success border-success/30' : 'bg-surface text-ink-2 border-line'}">
                        ${ws.is_public ? vt('ws.public') : vt('ws.private')}
                    </span>
                </div>
                <div>
                    <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('ws.created')}</div>
                    <div class="text-sm">${new Date(ws.created_at).toLocaleString()}</div>
                </div>
                <div>
                    <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('ws.lastUpdated')}</div>
                    <div class="text-sm">${new Date(ws.updated_at).toLocaleString()}</div>
                </div>
            </div>
            ${ws.tags.length > 0 ? html`
            <div>
                <div class="text-xs text-ink-2 uppercase tracking-wider mb-1">${vt('ws.tags')}</div>
                <div class="flex flex-wrap gap-1">
                    ${ws.tags.map(t => html`<span class="px-2 py-0.5 text-xs rounded bg-surface text-ink-2">${t}</span>`)}
                </div>
            </div>` : ''}
        </div>`;
    }

    private renderMembersTab() {
        return html`
        <div>
            <!-- Add Member Form -->
            <div class="flex gap-2 mb-4">
                <input type="text" class="flex-1 px-3 py-1.5 text-sm border border-line rounded-lg"
                    placeholder=${vt('ws.members.userPlaceholder')} .value=${this.newMemberId}
                    @input=${(e: Event) => { this.newMemberId = (e.target as HTMLInputElement).value; }} />
                <select class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card"
                    .value=${this.newMemberRole}
                    @change=${(e: Event) => { this.newMemberRole = (e.target as HTMLSelectElement).value; }}>
                    <option value="viewer">${vt('ws.members.role.viewer')}</option>
                    <option value="member">${vt('ws.members.role.member')}</option>
                    <option value="admin">${vt('ws.members.role.admin')}</option>
                </select>
                <button class="px-3 py-1.5 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                    @click=${() => this.addMember()}>${vt('ws.members.add')}</button>
            </div>

            <!-- Member List -->
            <div class="space-y-2">
                ${this.members.length === 0 ? html`<div class="text-center text-ink-2 py-8">${vt('ws.members.empty')}</div>` : ''}
                ${this.members.map(m => html`
                <div class="flex items-center justify-between p-3 bg-surface rounded-lg">
                    <div class="flex items-center gap-3">
                        <div class="w-8 h-8 rounded-full bg-line flex items-center justify-center text-xs font-bold text-ink-2">
                            ${m.user_id.charAt(0).toUpperCase()}
                        </div>
                        <div>
                            <div class="text-sm font-semibold">${m.user_id}</div>
                            <div class="text-xs text-ink-2">${vtWith('ws.members.joined', { time: this.relativeTime(m.joined_at) })}</div>
                        </div>
                    </div>
                    <div class="flex items-center gap-2">
                        <span class="px-2 py-0.5 text-xs rounded border ${ROLE_COLORS[m.role] || ROLE_COLORS.viewer}">${m.role}</span>
                        ${m.role !== 'owner' ? html`
                        <button class="text-xs text-danger hover:underline"
                            @click=${() => this.removeMember(m.user_id)}>${vt('ws.members.remove')}</button>` : ''}
                    </div>
                </div>`)}
            </div>
        </div>`;
    }

    private renderAssetsTab() {
        return html`
        <div class="space-y-2">
            ${this.assets.length === 0 ? html`<div class="text-center text-ink-2 py-8">${vt('ws.assets.empty')}</div>` : ''}
            ${this.assets.map(a => html`
            <div class="flex items-center gap-3 p-3 bg-surface rounded-lg">
                <div class="w-8 h-8 rounded-lg bg-card border border-line flex items-center justify-center">
                    <svg class="w-4 h-4 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
                        ><g innerHTML="${ASSET_TYPE_ICONS[a.asset_type] || ASSET_TYPE_ICONS.dataset}"></g></svg>
                </div>
                <div class="flex-1 min-w-0">
                    <div class="text-sm font-semibold truncate">${a.asset_id}</div>
                    <div class="text-xs text-ink-2">${vtWith('ws.assets.sharedBy', { type: a.asset_type, by: a.shared_by })}</div>
                </div>
                <div class="text-xs text-ink-2">${this.relativeTime(a.shared_at)}</div>
            </div>`)}
        </div>`;
    }

    private renderCommentsTab() {
        // Build comment tree — separate top-level and replies
        const topLevel = this.comments.filter(c => !c.parent_comment_id);
        const repliesOf = (parentId: string) => this.comments.filter(c => c.parent_comment_id === parentId);

        const renderComment = (c: Comment, depth = 0): ReturnType<typeof html> => {
            const replies = repliesOf(c.id);
            return html`
            <div class="${depth > 0 ? 'ml-8 border-l-2 border-line pl-4' : ''} mb-3">
                <div class="p-3 bg-surface rounded-lg">
                    <div class="flex items-center gap-2 mb-1">
                        <div class="w-6 h-6 rounded-full bg-line flex items-center justify-center text-[10px] font-bold text-ink-2">
                            ${c.created_by.charAt(0).toUpperCase()}
                        </div>
                        <span class="text-xs font-semibold">${c.created_by}</span>
                        <span class="text-xs text-ink-2">${this.relativeTime(c.created_at)}</span>
                        ${c.mentions.length > 0 ? html`
                        <span class="text-xs text-info">${c.mentions.map(m => '@' + m).join(' ')}</span>` : ''}
                    </div>
                    <p class="text-sm text-ink">${c.content}</p>
                </div>
                ${replies.map(r => renderComment(r, depth + 1))}
            </div>`;
        };

        return html`
        <div>
            <!-- Comment Input -->
            <div class="flex gap-2 mb-4">
                <input type="text" class="flex-1 px-3 py-1.5 text-sm border border-line rounded-lg"
                    placeholder=${vt('ws.comments.placeholder')}
                    .value=${this.commentText}
                    @input=${(e: Event) => { this.commentText = (e.target as HTMLInputElement).value; }}
                    @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter') this.postComment(); }} />
                <button class="px-3 py-1.5 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                    @click=${() => this.postComment()}>${vt('ws.comments.post')}</button>
            </div>
            <!-- Comment List -->
            ${this.comments.length === 0 ? html`<div class="text-center text-ink-2 py-8">${vt('ws.comments.empty')}</div>` : ''}
            ${topLevel.map(c => renderComment(c))}
        </div>`;
    }

    private renderActivityTab() {
        return html`
        <div class="space-y-3">
            ${this.activity.length === 0 ? html`<div class="text-center text-ink-2 py-8">${vt('ws.activity.empty')}</div>` : ''}
            ${this.activity.map(a => html`
            <div class="flex items-start gap-3">
                <div class="flex-shrink-0 w-8 h-8 rounded-full bg-surface flex items-center justify-center">
                    <svg class="w-4 h-4 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <g innerHTML="${this.activityIcon(a.action)}"></g>
                    </svg>
                </div>
                <div class="flex-1 min-w-0">
                    <div class="text-sm">
                        <span class="font-semibold">${a.actor}</span>
                        ${a.action === 'member.joined' ? vt('ws.activity.joined') : ''}
                        ${a.action === 'asset.shared' ? vtWith('ws.activity.shared', { type: a.resource_type }) : ''}
                        ${a.action === 'comment.created' ? vt('ws.activity.commented') : ''}
                    </div>
                    <div class="text-xs text-ink-2 mt-0.5">${this.relativeTime(a.timestamp)}</div>
                </div>
            </div>`)}
        </div>`;
    }
}
