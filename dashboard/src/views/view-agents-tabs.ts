// Structural split (650-line rule): members moved verbatim from view-agents.ts.

import { html } from 'lit';
import { ViewAgentsBase } from './view-agents-base';

export class ViewAgentsTabs extends ViewAgentsBase {
    protected renderDefinitions() {
        return html`
        <div class="bg-white rounded-xl border border-gray-100 overflow-hidden" aria-live="polite">
            <table class="w-full text-sm" role="table" aria-label="Agent definitions">
                <thead><tr class="border-b border-gray-100 text-left text-xs text-gray-500 uppercase">
                    <th class="px-5 py-3">Name</th>
                    <th class="px-5 py-3">Model</th>
                    <th class="px-5 py-3">Tools</th>
                    <th class="px-5 py-3">Status</th>
                    <th class="px-5 py-3">Created</th>
                    <th class="px-5 py-3">Actions</th>
                </tr></thead>
                <tbody>
                ${this.agents.length === 0 ? html`
                <tr><td colspan="6" class="px-5 py-12 text-center text-gray-500">
                    No agents defined. Click "+ New Agent" to create one.
                </td></tr>` : ''}
                ${this.agents.map(a => html`
                <tr class="border-b border-gray-50 hover:bg-gray-50 cursor-pointer" role="button" tabindex="0" aria-label="Agent: ${a.name}" @click=${() => this.loadAgentDetail(a.id)} @keydown=${(e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.loadAgentDetail(a.id); } }}>
                    <td class="px-5 py-3">
                        <div class="font-semibold">${a.name}</div>
                        <div class="text-xs text-gray-500 truncate max-w-xs">${a.description || 'No description'}</div>
                    </td>
                    <td class="px-5 py-3">
                        <span class="px-2 py-0.5 text-xs bg-gray-100 rounded font-mono">${a.model_name}</span>
                    </td>
                    <td class="px-5 py-3">
                        <span class="text-sm font-semibold">${a.tools_count ?? a.tools?.length ?? 0}</span>
                        <span class="text-xs text-gray-500 ml-1">tools</span>
                    </td>
                    <td class="px-5 py-3">${this.statusBadge(a.status)}</td>
                    <td class="px-5 py-3 text-xs text-gray-500">${new Date(a.created_at).toLocaleDateString()}</td>
                    <td class="px-5 py-3" @click=${(e: Event) => e.stopPropagation()}>
                        <div class="flex gap-2">
                            <button class="text-xs text-blue-600 hover:underline" aria-label="Edit agent ${a.name}" @click=${() => this.openEditModal(a)}>Edit</button>
                            <button class="text-xs text-red-600 hover:underline" aria-label="Delete agent ${a.name}" @click=${() => this.deleteAgent(a.id)}>Delete</button>
                        </div>
                    </td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    protected renderSessions() {
        return html`
        <div class="bg-white rounded-xl border border-gray-100 overflow-hidden" aria-live="polite">
            <table class="w-full text-sm" role="table" aria-label="Live agent sessions">
                    <th class="px-5 py-3">Session ID</th>
                    <th class="px-5 py-3">Agent</th>
                    <th class="px-5 py-3">User</th>
                    <th class="px-5 py-3">Messages</th>
                    <th class="px-5 py-3">Status</th>
                    <th class="px-5 py-3">Started</th>
                </tr></thead>
                <tbody>
                ${this.sessions.length === 0 ? html`
                <tr><td colspan="6" class="px-5 py-16 text-center text-gray-500">
                    <div class="inline-flex items-center justify-center w-14 h-14 rounded-full bg-gray-100 mb-4">
                        <svg class="w-7 h-7 text-gray-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                    </div>
                    <div class="text-sm font-semibold text-gray-600">No active sessions</div>
                    <div class="text-xs mt-2 max-w-sm mx-auto text-gray-500">Agent sessions will appear here in real-time once WebSocket integration is complete. Check back soon for live session tracking.</div>
                </td></tr>` : ''}
                ${this.sessions.map(s => html`
                <tr class="border-b border-gray-50 hover:bg-gray-50">
                    <td class="px-5 py-3 font-mono text-xs">${s.id.slice(0, 8)}</td>
                    <td class="px-5 py-3 font-semibold">${s.agent_name}</td>
                    <td class="px-5 py-3 text-gray-500">${s.user}</td>
                    <td class="px-5 py-3">${s.messages}</td>
                    <td class="px-5 py-3">${this.statusBadge(s.status)}</td>
                    <td class="px-5 py-3 text-xs text-gray-500">${new Date(s.started_at).toLocaleString()}</td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    protected renderEvaluations() {
        return html`
        <div class="flex items-center gap-2 mb-4">
            <button class="px-3 py-1.5 text-sm border border-gray-200 rounded-lg bg-white hover:bg-gray-50" aria-label="Refresh evaluations" @click=${() => this.loadEvaluations()}>Refresh</button>
            <button class="px-4 py-1.5 text-sm font-semibold bg-brand text-white rounded-lg hover:bg-black transition-colors" aria-label="Create new evaluation" @click=${() => { this.evalAgentId = this.agents[0]?.id || ''; this.showEvalModal = true; }}>+ New Evaluation</button>
        </div>
        <div class="bg-white rounded-xl border border-gray-100 overflow-hidden" aria-live="polite">
            <table class="w-full text-sm" role="table" aria-label="Agent evaluations">
                <thead><tr class="border-b border-gray-100 text-left text-xs text-gray-500 uppercase">
                    <th class="px-5 py-3">Evaluation</th>
                    <th class="px-5 py-3">Agent</th>
                    <th class="px-5 py-3">Status</th>
                    <th class="px-5 py-3">Score</th>
                    <th class="px-5 py-3">Runs</th>
                    <th class="px-5 py-3">Passed</th>
                    <th class="px-5 py-3">Actions</th>
                </tr></thead>
                <tbody>
                ${this.evaluations.length === 0 ? html`
                <tr><td colspan="7" class="px-5 py-12 text-center text-gray-500">
                    No evaluations yet. Create one to test your agents.
                </td></tr>` : ''}
                ${this.evaluations.map(e => html`
                <tr class="border-b border-gray-50 hover:bg-gray-50">
                    <td class="px-5 py-3 font-semibold">${e.name}</td>
                    <td class="px-5 py-3 text-gray-500">${(e as unknown as Record<string, string>).agent_name || '—'}</td>
                    <td class="px-5 py-3">${this.statusBadge(e.status)}</td>
                    <td class="px-5 py-3">${this.scoreBar(e.overall_score)}</td>
                    <td class="px-5 py-3">${e.run_count}</td>
                    <td class="px-5 py-3">${e.passed_count ?? '—'}</td>
                    <td class="px-5 py-3">
                        <button class="text-xs text-blue-600 hover:underline" aria-label="Run evaluation ${e.name}" @click=${() => this.runEvaluation(e.id)}>Run</button>
                    </td>
                </tr>`)}
                </tbody>
            </table>
        </div>`;
    }

    protected renderDeployments() {
        return html`
        <div class="flex items-center gap-2 mb-4">
            <button class="px-3 py-1.5 text-sm border border-gray-200 rounded-lg bg-white hover:bg-gray-50" aria-label="Refresh deployments" @click=${() => this.loadDeployments()}>Refresh</button>
        </div>

        ${this.deploymentsLoading ? html`<div class="text-center text-gray-500 py-8" role="status">Loading deployments...</div>` : ''}

        ${!this.deploymentsLoading && this.deployments.length === 0 ? html`
        <div class="bg-white rounded-xl border border-gray-100 p-12 text-center" aria-live="polite">
            <div class="text-4xl opacity-20 mb-3">🚀</div>
            <div class="text-gray-500">No model deployments yet. Deploy a model from the Model Registry to create an endpoint.</div>
        </div>` : ''}

        ${this.deployments.length > 0 ? html`
        <!-- Deployment Cards -->
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
            ${this.deployments.map(d => html`
            <div class="bg-white rounded-xl border border-gray-100 p-5 hover:shadow-md transition-shadow cursor-pointer"
                 @click=${() => this.loadDeploymentMetrics(d.id)}
                 role="button" tabindex="0" aria-label="Deployment: ${d.name}">
                <div class="flex items-center justify-between mb-3">
                    <div class="font-bold text-sm">${d.name}</div>
                    ${this.statusBadge(d.status)}
                </div>
                <div class="text-xs text-gray-500 mb-3 font-mono">${d.endpoint_path || '—'}</div>
                <div class="grid grid-cols-2 gap-3">
                    <div>
                        <div class="text-xs text-gray-500">Invocations</div>
                        <div class="text-lg font-bold">${this.formatNumber(d.invocation_count)}</div>
                    </div>
                    <div>
                        <div class="text-xs text-gray-500">Avg Latency</div>
                        <div class="text-lg font-bold ${d.avg_latency_ms > 500 ? 'text-red-500' : d.avg_latency_ms > 200 ? 'text-yellow-500' : 'text-green-500'}">${d.avg_latency_ms?.toFixed(0) || '—'}ms</div>
                    </div>
                </div>
                ${d.model_name ? html`<div class="mt-3 text-xs text-gray-500">Model: <span class="text-gray-600">${d.model_name}</span>${d.model_version ? html` <span class="text-gray-500">v${d.model_version}</span>` : ''}</div>` : ''}
            </div>`)}
        </div>

        <!-- Metrics Detail for Selected Endpoint -->
        ${Object.entries(this.deploymentMetrics).map(([endpointId, metrics]) => {
            const endpoint = this.deployments.find(d => d.id === endpointId);
            if (!endpoint || metrics.length === 0) return '';
            const latest = metrics[metrics.length - 1];
            return html`
            <div class="bg-white rounded-xl border border-gray-100 p-5 mb-4">
                <div class="flex items-center justify-between mb-4">
                    <div class="font-bold">${endpoint.name} — Recent Metrics</div>
                    <div class="text-xs text-gray-500">${metrics.length} data points</div>
                </div>
                <div class="grid grid-cols-5 gap-4">
                    <div class="text-center">
                        <div class="text-xs text-gray-500">P50 Latency</div>
                        <div class="text-lg font-bold">${latest.latency_p50?.toFixed(0) || '—'}ms</div>
                    </div>
                    <div class="text-center">
                        <div class="text-xs text-gray-500">P95 Latency</div>
                        <div class="text-lg font-bold ${latest.latency_p95 > 500 ? 'text-red-500' : ''}">${latest.latency_p95?.toFixed(0) || '—'}ms</div>
                    </div>
                    <div class="text-center">
                        <div class="text-xs text-gray-500">P99 Latency</div>
                        <div class="text-lg font-bold">${latest.latency_p99?.toFixed(0) || '—'}ms</div>
                    </div>
                    <div class="text-center">
                        <div class="text-xs text-gray-500">Throughput</div>
                        <div class="text-lg font-bold">${latest.throughput_rps?.toFixed(1) || '—'} rps</div>
                    </div>
                    <div class="text-center">
                        <div class="text-xs text-gray-500">Error Rate</div>
                        <div class="text-lg font-bold ${(latest.error_rate || 0) > 0.05 ? 'text-red-500' : 'text-green-500'}">${((latest.error_rate || 0) * 100).toFixed(2)}%</div>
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
