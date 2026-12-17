import { LitElement, html, nothing, svg } from 'lit';
import { customElement, state } from 'lit/decorators.js';
import { api } from '../lib/api';
import { GAP_MARKER, SCHEDULER_CLAUSE, SCHEDULER_GAP, SCHEDULER_NEXT_FIRE } from '../lib/dataops-api';
import '../components/saas-sidebar';

import type { Pipeline } from './view-pipelines-types';
import { CONFIG_FIELDS, NODE_H, NODE_W, PALETTE_ITEMS, PORT_R } from './view-pipelines-types';
import { ViewPipelinesBase } from './view-pipelines-base';
/* ──────────────────────────────────────────────────────────────────────
   View Component
   ────────────────────────────────────────────────────────────────────── */

@customElement('view-pipelines')
export class ViewPipelines extends ViewPipelinesBase {
    /* ── Render ────────────────────────────────────────────────────────── */

    render() {
        return html`
        <saas-sidebar currentPath="/admin/pipelines"></saas-sidebar>
        <main class="ml-60 min-h-screen bg-surface" role="main" aria-label="Pipelines management">
            ${this.editorMode === 'editor' ? this.renderEditor() : this.renderList()}
        </main>`;
    }

    /* ── List View ────────────────────────────────────────────────────── */

    renderList() {
        return html`
        <div class="p-8">
            <div class="flex items-center justify-between mb-6">
                <h1 class="text-2xl font-black font-display tracking-tight">Pipelines</h1>
                <div class="flex gap-2">
                    <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        @click=${() => this.importPipeline()}>Import JSON</button>
                    <button class="px-3 py-1.5 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        aria-label="Refresh pipelines" @click=${() => this.load()}>Refresh</button>
                    <button class="px-4 py-1.5 text-sm font-semibold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                        aria-label="Create new pipeline"
                        @click=${() => { this.showCreate = !this.showCreate; }}>+ New Pipeline</button>
                </div>
            </div>

            ${this.showCreate ? html`
            <div class="bg-card rounded-xl border border-line p-6 mb-6">
                <h3 class="text-sm font-semibold text-ink-2 mb-4">Create New Pipeline</h3>
                <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Name *</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            placeholder="My Pipeline" .value=${this.createName}
                            @input=${(e: Event) => { this.createName = (e.target as HTMLInputElement).value; }} />
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Description</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg"
                            placeholder="Pipeline description" .value=${this.createDescription}
                            @input=${(e: Event) => { this.createDescription = (e.target as HTMLInputElement).value; }} />
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-ink-2 mb-1">Schedule (cron)</label>
                        <input type="text" class="w-full px-3 py-2 text-sm border border-line rounded-lg font-mono"
                            placeholder="0 */6 * * *" .value=${this.createSchedule}
                            @input=${(e: Event) => { this.createSchedule = (e.target as HTMLInputElement).value; }} />
                        <div class="mt-1 text-xs text-warning" data-scheduler-gap="${SCHEDULER_GAP}">
                            ${SCHEDULER_GAP} · next fire ${SCHEDULER_NEXT_FIRE} · ${SCHEDULER_CLAUSE}
                        </div>
                    </div>
                </div>
                <div class="flex justify-end gap-2">
                    <button class="px-4 py-2 text-sm border border-line rounded-lg bg-card hover:bg-card-hover"
                        @click=${() => { this.showCreate = false; }}>Cancel</button>
                    <button class="px-4 py-2 text-sm font-bold bg-brand text-on-brand rounded-lg hover:bg-brand-hover transition-colors"
                        @click=${() => this.createPipeline()}>Create Pipeline</button>
                </div>
            </div>` : nothing}

            ${this.loading ? html`<div class="text-center text-ink-2 py-16">Loading...</div>` : html`
            <div class="bg-card rounded-xl border border-line overflow-hidden">
                <table class="w-full text-sm">
                    <thead><tr class="border-b border-line text-left text-xs text-ink-2 uppercase">
                        <th class="px-4 py-3">Name</th>
                        <th class="px-4 py-3">Status</th>
                        <th class="px-4 py-3">Schedule</th>
                        <th class="px-4 py-3">Steps</th>
                        <th class="px-4 py-3">Version</th>
                        <th class="px-4 py-3">Created</th>
                        <th class="px-4 py-3">Actions</th>
                    </tr></thead>
                    <tbody>
                    ${this.pipelines.length === 0
                        ? html`<tr><td colspan="7" class="px-4 py-12 text-center text-ink-2">No pipelines found. Create one to get started.</td></tr>`
                        : this.pipelines.map(p => html`
                        <tr class="border-b border-line hover:bg-card-hover">
                            <td class="px-4 py-3">
                                <button class="font-semibold text-info hover:underline text-left"
                                    @click=${() => this.openEditor(p)}>${p.name}</button>
                                ${p.description ? html`<div class="text-xs text-ink-2">${p.description}</div>` : nothing}
                            </td>
                            <td class="px-4 py-3">${this.statusBadge(p.status)}</td>
                            <td class="px-4 py-3 font-mono text-xs" data-scheduler-gap="${SCHEDULER_GAP}">
                                ${p.schedule || 'Manual'}
                                <span class="ml-1 text-warning" data-marker="${GAP_MARKER}" title="${SCHEDULER_GAP} · ${SCHEDULER_CLAUSE}">(${GAP_MARKER})</span>
                            </td>
                            <td class="px-4 py-3 text-xs">${p.step_count} steps</td>
                            <td class="px-4 py-3 text-xs text-ink-2">v${p.version}</td>
                            <td class="px-4 py-3 text-xs text-ink-2">${new Date(p.created_at).toLocaleString()}</td>
                            <td class="px-4 py-3">
                                <div class="flex gap-2">
                                    <button class="text-xs text-info hover:underline"
                                        @click=${() => this.openEditor(p)}>Edit</button>
                                    <button class="text-xs text-danger hover:underline"
                                        @click=${() => this.deletePipeline(p.id)}>Delete</button>
                                </div>
                            </td>
                        </tr>`)}
                    </tbody>
                </table>
            </div>`}

            <!-- 05 forward surfaces: target-state compiler · drift engine · expectation CRUD = gap -->
            <section data-marker="${GAP_MARKER}" aria-label="Declarative compiler, drift remediation and data expectations (forward)" class="mt-6 p-5 rounded-xl border border-dashed border-line-hover bg-card">
                <div class="flex items-center gap-2 mb-2">
                    <span class="text-xs px-2 py-0.5 rounded bg-warning-bg text-warning font-semibold" data-marker="${GAP_MARKER}">${GAP_MARKER}</span>
                    <h3 class="text-sm font-semibold">Target-state compiler · Drift remediation · Data expectations</h3>
                </div>
                <p class="text-xs text-ink-2 leading-relaxed">
                    No declarative compiler, remediation engine or expectation-CRUD endpoint exists in the
                    verified inventory (VOY-05-901…-905 designed-forward). The target-state toggle, compiler
                    dry-run derived DAG, drift-remediation card and data-expectation editor all render honest
                    <code>${GAP_MARKER}</code> / <code>unavailable</code> — never a fabricated derived DAG or a
                    fake remediation. Publish/run stays blocked until a human presses run (human-only gate).
                </p>
            </section>
        </div>`;
    }

    /* ── DAG Editor View ──────────────────────────────────────────────── */

    renderEditor() {
        const pipeline = this.editorPipeline!;
        return html`
        <!-- Top bar -->
        <div class="sticky top-0 bg-card border-b border-line px-4 py-2 flex items-center gap-4" style="z-index:var(--vy-zindex-sticky)">
            <button class="text-ink-2 hover:text-ink text-lg" @click=${() => this.closeEditor()}>&larr;</button>
            <h2 class="font-bold text-base flex-1">${pipeline.name}</h2>
            ${this.statusBadge(pipeline.status)}
            <span class="text-xs text-ink-2">${this.dagNodes.length} nodes &middot; ${this.dagEdges.length} edges</span>
            <button class="px-3 py-1.5 text-xs border border-line rounded-lg bg-card hover:bg-card-hover"
                @click=${() => this.exportPipeline()}>Export JSON</button>
            <button class="px-3 py-1.5 text-xs border border-info/30 rounded-lg bg-info-bg text-info hover:bg-info-bg"
                @click=${() => this.validateDag()}>Validate</button>
            <button class="px-3 py-1.5 text-xs font-semibold bg-obsidiana-700 text-on-brand rounded-lg hover:bg-obsidiana-800 ${this.saving ? 'opacity-50' : ''}"
                ?disabled=${this.saving}
                @click=${() => this.saveDag()}>${this.saving ? 'Saving...' : 'Save'}</button>
        </div>

        <div class="flex" style="height: calc(100vh - 52px)">
            <!-- Left: Node Palette -->
            <div class="w-48 bg-card border-r border-line p-3 overflow-y-auto flex-shrink-0">
                <h4 class="text-xs font-semibold text-ink-2 uppercase mb-3">Node Palette</h4>
                <div class="space-y-1.5">
                    ${PALETTE_ITEMS.map(item => html`
                    <div class="flex items-center gap-2 px-2.5 py-2 rounded-lg border border-line bg-surface hover:bg-card-hover cursor-grab text-sm select-none"
                        draggable="true"
                        @dragstart=${(e: DragEvent) => {
                            e.dataTransfer?.setData('text/plain', item.type);
                        }}
                        @click=${() => this.addNodeAtCenter(item.type)}>
                        <span class="text-base">${item.icon}</span>
                        <span class="font-medium text-xs">${item.label}</span>
                    </div>`)}
                </div>

                <!-- Validation results -->
                ${this.dagValidation ? html`
                <div class="mt-4 pt-3 border-t border-line">
                    <h4 class="text-xs font-semibold mb-2 ${this.dagValidation.valid ? 'text-success' : 'text-danger'}">
                        ${this.dagValidation.valid ? '✓ Valid DAG' : '✗ Invalid DAG'}
                    </h4>
                    ${this.dagValidation.errors.map(err => html`
                    <div class="text-xs text-danger mb-1">• ${err.message}</div>`)}
                    ${this.dagValidation.warnings.map(w => html`
                    <div class="text-xs text-warning mb-1">⚠ ${w.message}</div>`)}
                    ${this.dagValidation.execution_order.length > 0 ? html`
                    <div class="mt-2">
                        <div class="text-xs text-ink-2 mb-1">Execution order:</div>
                        ${this.dagValidation.execution_order.map((id, i) => {
                            const node = this.dagNodes.find(n => n.id === id);
                            return html`<div class="text-xs text-ink-2">${i + 1}. ${node?.name || id.slice(0, 8)}</div>`;
                        })}
                    </div>` : nothing}
                </div>` : nothing}

                <!-- Help -->
                <div class="mt-4 pt-3 border-t border-line text-xs text-ink-2 space-y-1">
                    <div><b>Click</b> node = select</div>
                    <div><b>Drag</b> node = move</div>
                    <div><b>Drag</b> canvas = pan</div>
                    <div><b>Scroll</b> = zoom</div>
                    <div><b>Click port</b> = connect</div>
                </div>
            </div>

            <!-- Center: Canvas -->
            <div class="flex-1 relative overflow-hidden dag-canvas"
                style="background:var(--vy-surface-card-hover);z-index:var(--vy-zindex-base);cursor:${this.connecting ? 'crosshair' : this._panning ? 'grabbing' : 'grab'}"
                @mousedown=${this.onCanvasMouseDown}
                @wheel=${(e: WheelEvent) => this.onCanvasWheel(e)}
                @dragover=${(e: DragEvent) => { e.preventDefault(); }}
                @drop=${(e: DragEvent) => {
                    e.preventDefault();
                    const type = e.dataTransfer?.getData('text/plain');
                    if (type) this.addNodeFromPalette(type, e);
                }}>

                <!-- Zoom controls -->
                <div class="absolute top-3 right-3 flex items-center gap-1" style="z-index:var(--vy-zindex-sticky)">
                    <button class="w-7 h-7 border border-line rounded bg-card text-sm flex items-center justify-center hover:bg-card-hover"
                        @click=${() => { this.canvasZoom = Math.min(3, this.canvasZoom * 1.2); }}>+</button>
                    <span class="text-xs text-ink-2 w-10 text-center">${(this.canvasZoom * 100).toFixed(0)}%</span>
                    <button class="w-7 h-7 border border-line rounded bg-card text-sm flex items-center justify-center hover:bg-card-hover"
                        @click=${() => { this.canvasZoom = Math.max(0.2, this.canvasZoom * 0.8); }}>−</button>
                    <button class="px-2 h-7 border border-line rounded bg-card text-xs hover:bg-card-hover"
                        @click=${() => { this.canvasZoom = 1; this.canvasPanX = 0; this.canvasPanY = 0; }}>Fit</button>
                </div>

                <!-- Connecting mode banner -->
                ${this.connecting ? html`
                <div class="absolute top-3 left-1/2 -translate-x-1/2 px-4 py-1.5 bg-info text-on-brand text-xs font-medium rounded-full shadow" style="z-index:var(--vy-zindex-sticky)">
                    Click a target node to connect &middot; <button class="underline" @click=${() => { this.connecting = null; }}>Cancel</button>
                </div>` : nothing}

                <!-- Canvas transform layer -->
                <div style="position:absolute;top:0;left:0;width:100%;height:100%;transform-origin:0 0;transform:translate(${this.canvasPanX}px,${this.canvasPanY}px) scale(${this.canvasZoom})">

                    <!-- Grid pattern -->
                    <svg style="position:absolute;top:0;left:0;width:2000px;height:2000px;pointer-events:none;opacity:0.3">
                        <defs>
                            <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
                                <path d="M 40 0 L 0 0 0 40" fill="none" stroke-width="0.5" style="stroke:var(--vy-border)"/>
                            </pattern>
                        </defs>
                        <rect width="2000" height="2000" fill="url(#grid)"/>
                    </svg>

                    <!-- Edges (SVG) -->
                    <svg style="position:absolute;top:0;left:0;width:2000px;height:2000px;pointer-events:none;overflow:visible">
                        ${this.dagEdges.map(edge => {
                            const srcNode = this.dagNodes.find(n => n.id === edge.source);
                            const tgtNode = this.dagNodes.find(n => n.id === edge.target);
                            if (!srcNode || !tgtNode) return svg``;

                            const sx = srcNode.x + NODE_W;
                            const sy = srcNode.y + NODE_H / 2;
                            const tx = tgtNode.x;
                            const ty = tgtNode.y + NODE_H / 2;
                            const mx = (sx + tx) / 2;

                            return svg`
                            <path d="M ${sx} ${sy} C ${mx} ${sy}, ${mx} ${ty}, ${tx} ${ty}"
                                fill="none" stroke-width="2" stroke-dasharray="${this.connecting ? '6,3' : 'none'}"
                                style="stroke:var(--vy-text-muted)"
                            />
                            <!-- Arrowhead -->
                            <polygon points="${tx},${ty} ${tx - 8},${ty - 5} ${tx - 8},${ty + 5}"
                                style="fill:var(--vy-text-muted)"/>
                            <!-- Delete edge button (hover area) -->
                            <circle cx="${(sx + tx) / 2}" cy="${(sy + ty) / 2}" r="8"
                                stroke-width="1"
                                style="fill:var(--vy-surface-card);stroke:var(--vy-border-hover);pointer-events:all;cursor:pointer"
                                @click=${() => this.removeEdge(edge.source, edge.target)}
                            />
                            <text x="${(sx + tx) / 2}" y="${(sy + ty) / 2 + 4}" text-anchor="middle"
                                font-size="10" style="fill:var(--vy-text-muted);pointer-events:none">×</text>
                            `;
                        })}
                    </svg>

                    <!-- Nodes -->
                    ${this.dagNodes.map(node => {
                        const color = this.nodeColor(node.step_type);
                        const isSelected = this.selectedNode?.id === node.id;
                        const isConnectSource = this.connecting?.fromId === node.id;
                        const paletteItem = PALETTE_ITEMS.find(p => p.type === node.step_type);
                        const icon = paletteItem?.icon || '⬡';

                        return html`
                        <div class="dag-node"
                            style="position:absolute;left:${node.x}px;top:${node.y}px;width:${NODE_W}px;height:${NODE_H}px;cursor:pointer;z-index:${isSelected ? 'var(--vy-zindex-sticky)' : 'var(--vy-zindex-base)'}"
                            @mousedown=${(e: MouseEvent) => this.onNodeMouseDown(node, e)}
                            @click=${(e: Event) => { e.stopPropagation(); this.selectNode(node); }}>

                            <!-- Node body -->
                            <div style="width:100%;height:100%;background:var(--vy-surface-card);border:2px solid ${isSelected ? color : isConnectSource ? 'var(--vy-info)' : 'var(--vy-border)'};border-radius:10px;box-shadow:${isSelected ? `0 0 0 3px color-mix(in srgb, ${color} 19%, transparent), 0 4px 12px color-mix(in srgb, var(--vy-color-ink-default) 10%, transparent)` : '0 1px 3px color-mix(in srgb, var(--vy-color-ink-default) 6%, transparent)'};display:flex;align-items:center;gap:8px;padding:0 14px;transition:border-color 150ms,box-shadow 150ms">
                                <div style="width:32px;height:32px;border-radius:8px;background:color-mix(in srgb, ${color} 8%, transparent);display:flex;align-items:center;justify-content:center;font-size:16px;flex-shrink:0">${icon}</div>
                                <div style="flex:1;min-width:0">
                                    <div style="font-size:12px;font-weight:600;color:var(--vy-text-primary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${node.name}</div>
                                    <div style="font-size:10px;color:var(--vy-text-secondary)">${node.step_type}</div>
                                </div>
                            </div>

                            <!-- Input port (left) -->
                            <div style="position:absolute;left:${-PORT_R}px;top:${NODE_H / 2 - PORT_R}px;width:${PORT_R * 2}px;height:${PORT_R * 2}px;border-radius:50%;background:${this.connecting ? 'var(--vy-info)' : 'var(--vy-border-hover)'};border:2px solid var(--vy-color-paper-default);cursor:crosshair;z-index:var(--vy-zindex-base)"
                                @click=${(e: Event) => { e.stopPropagation(); /* Input port — no action, select node handles it */ }}></div>

                            <!-- Output port (right) -->
                            <div style="position:absolute;right:${-PORT_R}px;top:${NODE_H / 2 - PORT_R}px;width:${PORT_R * 2}px;height:${PORT_R * 2}px;border-radius:50%;background:${isConnectSource ? 'var(--vy-info)' : 'var(--vy-border-hover)'};border:2px solid var(--vy-color-paper-default);cursor:crosshair;z-index:var(--vy-zindex-base)"
                                @click=${(e: Event) => { e.stopPropagation(); this.startConnect(node.id); }}></div>
                        </div>`;
                    })}

                    <!-- Empty state -->
                    ${this.dagNodes.length === 0 ? html`
                    <div style="position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);text-align:center">
                        <div style="font-size:48px;opacity:0.15;margin-bottom:12px">⬡</div>
                        <div style="font-size:14px;color:var(--vy-text-secondary);margin-bottom:4px">Drag nodes from the palette to build your pipeline</div>
                        <div style="font-size:12px;color:var(--vy-text-muted)">or click a palette item to add it at center</div>
                    </div>` : nothing}
                </div>
            </div>

            <!-- Right: Config Panel -->
            ${this.renderConfigPanel()}
        </div>`;
    }

    /* ── Config Panel ─────────────────────────────────────────────────── */

    renderConfigPanel() {
        const node = this.selectedNode;
        if (!node) {
            return html`
            <div class="w-72 bg-card border-l border-line p-4 overflow-y-auto flex-shrink-0">
                <div class="text-center text-ink-2 py-12">
                    <div style="font-size:32px;opacity:0.2;margin-bottom:8px">⚙️</div>
                    <div class="text-sm">Select a node to configure</div>
                </div>
            </div>`;
        }

        const configFields = CONFIG_FIELDS[node.step_type] || [];
        const color = this.nodeColor(node.step_type);
        const paletteItem = PALETTE_ITEMS.find(p => p.type === node.step_type);

        return html`
        <div class="w-72 bg-card border-l border-line overflow-y-auto flex-shrink-0">
            <div class="p-4 border-b border-line">
                <div class="flex items-center gap-2 mb-3">
                    <div class="w-8 h-8 rounded-lg flex items-center justify-center text-lg" style="background:${color}15">${paletteItem?.icon || '⬡'}</div>
                    <div>
                        <div class="font-semibold text-sm">${node.name}</div>
                        <div class="text-xs text-ink-2">${node.step_type}</div>
                    </div>
                </div>
                <div class="text-xs text-ink-2 mb-2">ID: ${node.id.slice(0, 12)}...</div>
            </div>

            <div class="p-4 space-y-4">
                <!-- Name -->
                <div>
                    <label class="block text-xs font-medium text-ink-2 mb-1">Node Name</label>
                    <input type="text" class="w-full px-3 py-1.5 text-sm border border-line rounded-lg"
                        .value=${node.name}
                        @input=${(e: Event) => this.updateNodeName((e.target as HTMLInputElement).value)} />
                </div>

                <!-- Transform-specific config fields -->
                ${configFields.length > 0 ? html`
                <div class="pt-3 border-t border-line">
                    <h5 class="text-xs font-semibold text-ink-2 mb-3">Configuration</h5>
                    ${configFields.map(field => html`
                    <div class="mb-3">
                        <label class="block text-xs font-medium text-ink-2 mb-1">${field.label}</label>
                        ${field.type === 'select' ? html`
                        <select class="w-full px-3 py-1.5 text-sm border border-line rounded-lg bg-card"
                            .value=${(node.config[field.key] as string) || ''}
                            @change=${(e: Event) => this.updateNodeConfig(field.key, (e.target as HTMLSelectElement).value)}>
                            <option value="">Select...</option>
                            ${field.key === 'operator' ? html`
                                <option value="==">== (equals)</option>
                                <option value="!=">!= (not equals)</option>
                                <option value=">">> (greater)</option>
                                <option value="<">< (less)</option>
                                <option value=">=">>= (greater or equal)</option>
                                <option value="<="><= (less or equal)</option>
                                <option value="in">in (list contains)</option>
                                <option value="not_in">not in</option>
                                <option value="contains">contains</option>
                                <option value="starts_with">starts with</option>
                                <option value="ends_with">ends with</option>
                            ` : field.key === 'join_type' ? html`
                                <option value="inner">Inner</option>
                                <option value="left">Left</option>
                                <option value="right">Right</option>
                                <option value="full">Full</option>
                            ` : field.key === 'sort_direction' ? html`
                                <option value="asc">Ascending</option>
                                <option value="desc">Descending</option>
                            ` : field.key === 'keep' ? html`
                                <option value="first">First</option>
                                <option value="last">Last</option>
                            ` : field.key === 'flatten_type' ? html`
                                <option value="list">List (explode)</option>
                                <option value="nested_dict">Nested Dict (flatten keys)</option>
                            ` : nothing}
                        </select>` : html`
                        <input type="text" class="w-full px-3 py-1.5 text-sm border border-line rounded-lg font-mono"
                            placeholder=${field.placeholder || ''}
                            .value=${(node.config[field.key] as string) || ''}
                            @input=${(e: Event) => this.updateNodeConfig(field.key, (e.target as HTMLInputElement).value)} />`}
                    </div>`)}
                </div>` : nothing}

                <!-- Raw config editor -->
                <div class="pt-3 border-t border-line">
                    <h5 class="text-xs font-semibold text-ink-2 mb-2">Raw Config (JSON)</h5>
                    <textarea class="w-full px-3 py-2 text-xs font-mono border border-line rounded-lg h-24 resize-none"
                        .value=${JSON.stringify(node.config, null, 2)}
                        @change=${(e: Event) => {
                            try {
                                const parsed = JSON.parse((e.target as HTMLTextAreaElement).value);
                                this.selectedNode = { ...node, config: parsed };
                                this.dagNodes = this.dagNodes.map(n => n.id === node.id ? this.selectedNode! : n);
                            } catch { /* ignore invalid JSON */ }
                        }}></textarea>
                </div>

                <!-- Connected edges -->
                <div class="pt-3 border-t border-line">
                    <h5 class="text-xs font-semibold text-ink-2 mb-2">Connections</h5>
                    ${(() => {
                        const incoming = this.dagEdges.filter(e => e.target === node.id);
                        const outgoing = this.dagEdges.filter(e => e.source === node.id);
                        return html`
                        ${incoming.length > 0 ? html`
                        <div class="mb-2">
                            <div class="text-xs text-ink-2 mb-1">Inputs:</div>
                            ${incoming.map(e => {
                                const srcNode = this.dagNodes.find(n => n.id === e.source);
                                return html`<div class="text-xs flex items-center gap-1 mb-0.5">
                                    <span style="color:${this.nodeColor(srcNode?.step_type || '')}">${srcNode?.name || e.source.slice(0, 8)}</span>
                                    <button class="text-danger hover:text-danger ml-auto" @click=${() => this.removeEdge(e.source, e.target)}>×</button>
                                </div>`;
                            })}
                        </div>` : nothing}
                        ${outgoing.length > 0 ? html`
                        <div>
                            <div class="text-xs text-ink-2 mb-1">Outputs:</div>
                            ${outgoing.map(e => {
                                const tgtNode = this.dagNodes.find(n => n.id === e.target);
                                return html`<div class="text-xs flex items-center gap-1 mb-0.5">
                                    <span style="color:${this.nodeColor(tgtNode?.step_type || '')}">${tgtNode?.name || e.target.slice(0, 8)}</span>
                                    <button class="text-danger hover:text-danger ml-auto" @click=${() => this.removeEdge(e.source, e.target)}>×</button>
                                </div>`;
                            })}
                        </div>` : nothing}
                        ${incoming.length === 0 && outgoing.length === 0 ? html`
                        <div class="text-xs text-ink-2">No connections</div>` : nothing}`;
                    })()}
                </div>

                <!-- Actions -->
                <div class="pt-3 border-t border-line flex gap-2">
                    <button class="flex-1 px-3 py-1.5 text-xs border border-info/30 rounded-lg bg-info-bg text-info hover:bg-info-bg"
                        @click=${() => this.startConnect(node.id)}>
                        Connect →
                    </button>
                    <button class="px-3 py-1.5 text-xs border border-danger/30 rounded-lg bg-danger-bg text-danger hover:bg-danger-bg"
                        @click=${() => this.removeNode(node.id)}>
                        Delete
                    </button>
                </div>
            </div>
        </div>`;
    }
}
