// Structural split (650-line rule): members moved verbatim from view-agents.ts.

import { html } from 'lit';
import { ViewAgentsBase } from './view-agents-base';
import { t as vt, tWith as vtWith } from './view-agents-tabs-strings';

export class ViewAgentsTabs extends ViewAgentsBase {
    protected renderDefinitions() {
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
            <table class="w-full text-sm" role="table" aria-label=${vt('agentsTabs.definitions.aria')}>
                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                    <th class="px-5 py-3">${vt('agentsTabs.definitions.name')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.definitions.model')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.definitions.tools')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.status')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.definitions.created')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.actions')}</th>
                </tr></thead>
                <tbody>
                ${this.agents.length === 0 ? html`
                <tr><td colspan="6" class="px-5 py-12 text-center text-ink-2">
                    ${vt('agentsTabs.definitions.empty')}
                </td></tr>` : ''}
                ${this.agents.map(a => html`
                <tr class="border-b border-line hover:bg-card-hover cursor-pointer" role="button" tabindex="0" data-testid="agent-row" data-agent-name=${a.name} aria-label="${vtWith('agentsTabs.definitions.rowAria', { name: a.name })}" @click=${() => this.loadAgentDetail(a.id)} @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.loadAgentDetail(a.id); } }}>
                    <td class="px-5 py-3">
                        <div class="font-semibold">${a.name}</div>
                        <div class="text-xs text-ink-2 truncate max-w-xs">${a.description || vt('agentsTabs.definitions.noDescription')}</div>
                    </td>
                    <td class="px-5 py-3">
                        <span class="px-2 py-0.5 text-xs bg-surface rounded font-mono">${this.configIdChip(a.model_name)}</span>
                    </td>
                    <td class="px-5 py-3">
                        <span class="text-sm font-semibold">${a.tools_count ?? a.tools?.length ?? 0}</span>
                        <span class="text-xs text-ink-2 ml-1">${vt('agentsTabs.definitions.toolsUnit')}</span>
                    </td>
                    <td class="px-5 py-3">${this.statusBadge(a.status)}</td>
                    <td class="px-5 py-3 text-xs text-ink-2">${new Date(a.created_at).toLocaleDateString()}</td>
                    <td class="px-5 py-3" @click=${(e: Event) => e.stopPropagation()}>
                        <div class="flex gap-2">
                            <button class="text-xs text-info hover:underline" aria-label="${vtWith('agentsTabs.definitions.editAria', { name: a.name })}" @click=${() => this.openEditModal(a)}>${vt('agentsTabs.definitions.edit')}</button>
                            <button class="text-xs text-danger hover:underline" aria-label="${vtWith('agentsTabs.definitions.deleteAria', { name: a.name })}" @click=${() => this.deleteAgent(a.id)}>${vt('agentsTabs.definitions.delete')}</button>
                        </div>
                    </td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    protected renderSessions() {
        return html`
        <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
            <table class="w-full text-sm" role="table" aria-label=${vt('agentsTabs.sessions.aria')}>
                    <th class="px-5 py-3">${vt('agentsTabs.sessions.sessionId')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.agent')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.sessions.user')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.sessions.messages')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.status')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.sessions.started')}</th>
                </tr></thead>
                <tbody>
                ${this.sessions.length === 0 ? html`
                <tr><td colspan="6" class="px-5 py-16 text-center text-ink-2">
                    <div class="inline-flex items-center justify-center w-14 h-14 rounded-full bg-surface mb-4">
                        <svg class="w-7 h-7 text-ink-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                    </div>
                    <div class="text-sm font-semibold text-ink-2">${vt('agentsTabs.sessions.emptyTitle')}</div>
                    <div class="text-xs mt-2 max-w-sm mx-auto text-ink-2">${vt('agentsTabs.sessions.emptyNote')}</div>
                </td></tr>` : ''}
                ${this.sessions.map(s => html`
                <tr class="border-b border-line hover:bg-card-hover">
                    <td class="px-5 py-3 font-mono text-xs">${s.id.slice(0, 8)}</td>
                    <td class="px-5 py-3 font-semibold">${s.agent_name}</td>
                    <td class="px-5 py-3 text-ink-2">${s.user}</td>
                    <td class="px-5 py-3">${s.messages}</td>
                    <td class="px-5 py-3">${this.statusBadge(s.status)}</td>
                    <td class="px-5 py-3 text-xs text-ink-2">${new Date(s.started_at).toLocaleString()}</td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    protected renderEvaluations() {
        return html`
        <div class="flex items-center gap-2 mb-4">
            <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover" aria-label=${vt('agentsTabs.evals.refreshAria')} @click=${() => this.loadEvaluations()}>${vt('agentsTabs.refresh')}</button>
            <button class="px-4 py-1.5 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors" aria-label=${vt('agentsTabs.evals.newAria')} @click=${() => { this.evalAgentId = this.agents[0]?.id || ''; this.showEvalModal = true; }}>${vt('agentsTabs.evals.new')}</button>
        </div>
        <div class="bg-card rounded-xl border border-line overflow-hidden" aria-live="polite">
            <table class="w-full text-sm" role="table" aria-label=${vt('agentsTabs.evals.aria')}>
                <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                    <th class="px-5 py-3">${vt('agentsTabs.evals.evaluation')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.agent')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.status')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.evals.score')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.evals.runs')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.evals.passed')}</th>
                    <th class="px-5 py-3">${vt('agentsTabs.actions')}</th>
                </tr></thead>
                <tbody>
                ${this.evaluations.length === 0 ? html`
                <tr><td colspan="7" class="px-5 py-12 text-center text-ink-2">
                    ${vt('agentsTabs.evals.empty')}
                </td></tr>` : ''}
                ${this.evaluations.map(e => html`
                <tr class="border-b border-line hover:bg-card-hover">
                    <td class="px-5 py-3 font-semibold">${e.name}</td>
                    <td class="px-5 py-3 text-ink-2">${(e as unknown as Record<string, string>).agent_name || '—'}</td>
                    <td class="px-5 py-3">${this.statusBadge(e.status)}</td>
                    <td class="px-5 py-3">${this.scoreBar(e.overall_score)}</td>
                    <td class="px-5 py-3">${e.run_count}</td>
                    <td class="px-5 py-3">${e.passed_count ?? '—'}</td>
                    <td class="px-5 py-3">
                        <button class="text-xs text-info hover:underline" aria-label="${vtWith('agentsTabs.evals.runAria', { name: e.name })}" @click=${() => this.runEvaluation(e.id)}>${vt('agentsTabs.evals.run')}</button>
                    </td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    protected renderDeployments() {
        return html`
        <div class="flex items-center gap-2 mb-4">
            <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover" aria-label=${vt('agentsTabs.deploys.refreshAria')} @click=${() => this.loadDeployments()}>${vt('agentsTabs.refresh')}</button>
        </div>

        ${this.deploymentsLoading ? html`<div class="text-center text-ink-2 py-8" role="status">${vt('agentsTabs.deploys.loading')}</div>` : ''}

        ${!this.deploymentsLoading && this.deployments.length === 0 ? html`
        <div class="bg-card rounded-xl border border-line p-12 text-center" aria-live="polite">
            <div class="text-4xl opacity-20 mb-3">🚀</div>
            <div class="text-ink-2">${vt('agentsTabs.deploys.empty')}</div>
        </div>` : ''}

        ${this.deployments.length > 0 ? html`
        <!-- Deployment Cards -->
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
            ${this.deployments.map(d => html`
            <div class="bg-card rounded-xl border border-line p-5 hover:shadow-md transition-shadow cursor-pointer"
                 @click=${() => this.loadDeploymentMetrics(d.id)}
                 role="button" tabindex="0" aria-label="${vtWith('agentsTabs.deploys.rowAria', { name: d.name })}">
                <div class="flex items-center justify-between mb-3">
                    <div class="font-bold text-sm">${d.name}</div>
                    ${this.statusBadge(d.status)}
                </div>
                <div class="text-xs text-ink-2 mb-3 font-mono">${d.endpoint_path || '—'}</div>
                <div class="grid grid-cols-2 gap-3">
                    <div>
                        <div class="text-xs text-ink-2">${vt('agentsTabs.deploys.invocations')}</div>
                        <div class="text-lg font-bold">${this.formatNumber(d.invocation_count)}</div>
                    </div>
                    <div>
                        <div class="text-xs text-ink-2">${vt('agentsTabs.deploys.avgLatency')}</div>
                        <div class="text-lg font-bold ${d.avg_latency_ms > 500 ? 'text-danger' : d.avg_latency_ms > 200 ? 'text-warning' : 'text-success'}">${d.avg_latency_ms?.toFixed(0) || '—'}ms</div>
                    </div>
                </div>
                <!-- D-02: the governed config id only (ID display law), honest
                     empty state when the data layer stores none — never a raw
                     model_name echo, never a brand. -->
                <div class="mt-3 text-xs text-ink-2">${vt('agentsTabs.deploys.model')} ${this.configIdChip(d.model_name)}${d.model_version ? html` <span class="text-ink-2">v${d.model_version}</span>` : ''}</div>
            </div>`)}
        </div>

        <!-- Metrics Detail for Selected Endpoint -->
        ${Object.entries(this.deploymentMetrics).map(([endpointId, metrics]) => {
            const endpoint = this.deployments.find(d => d.id === endpointId);
            if (!endpoint || metrics.length === 0) return '';
            const latest = metrics.at(-1);
            if (!latest) return '';
            return html`
            <div class="bg-card rounded-xl border border-line p-5 mb-4">
                <div class="flex items-center justify-between mb-4">
                    <div class="font-bold">${vtWith('agentsTabs.deploys.recentMetrics', { name: endpoint.name })}</div>
                    <div class="text-xs text-ink-2">${vtWith('agentsTabs.deploys.dataPoints', { count: metrics.length })}</div>
                </div>
                <div class="grid grid-cols-5 gap-4">
                    <div class="text-center">
                        <div class="text-xs text-ink-2">${vt('agentsTabs.deploys.p50')}</div>
                        <div class="text-lg font-bold">${latest.latency_p50?.toFixed(0) || '—'}ms</div>
                    </div>
                    <div class="text-center">
                        <div class="text-xs text-ink-2">${vt('agentsTabs.deploys.p95')}</div>
                        <div class="text-lg font-bold ${latest.latency_p95 > 500 ? 'text-danger' : ''}">${latest.latency_p95?.toFixed(0) || '—'}ms</div>
                    </div>
                    <div class="text-center">
                        <div class="text-xs text-ink-2">${vt('agentsTabs.deploys.p99')}</div>
                        <div class="text-lg font-bold">${latest.latency_p99?.toFixed(0) || '—'}ms</div>
                    </div>
                    <div class="text-center">
                        <div class="text-xs text-ink-2">${vt('agentsTabs.deploys.throughput')}</div>
                        <div class="text-lg font-bold">${latest.throughput_rps?.toFixed(1) || '—'} rps</div>
                    </div>
                    <div class="text-center">
                        <div class="text-xs text-ink-2">${vt('agentsTabs.deploys.errorRate')}</div>
                        <div class="text-lg font-bold ${(latest.error_rate || 0) > 0.05 ? 'text-danger' : 'text-success'}">${((latest.error_rate || 0) * 100).toFixed(2)}%</div>
                    </div>
                </div>
            </div>`;
        })}` : ''}
        `;
    }

    private formatNumber(n: number): string {
        if (n >= 1000000) return (n / 1000000).toFixed(1) + 'M';
        if (n >= 1000) return (n / 1000).toFixed(1) + 'K';
        return String(n);
    }

}
