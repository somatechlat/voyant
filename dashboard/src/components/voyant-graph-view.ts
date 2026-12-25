import { LitElement, html, svg } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';

import type { SimNode } from './voyant-graph-view-types';
import { MAX_ZOOM, MINIMAP_H, MINIMAP_W, MIN_ZOOM, TYPE_COLORS } from './voyant-graph-view-types';
import { reportUnavailable } from '../lib/api';
export type { GraphEdge, GraphNode } from './voyant-graph-view-types';
import { VoyantGraphViewInteract } from './voyant-graph-view-interact';
/* ──────────────────────────────────────────────
   Component
   ────────────────────────────────────────────── */

@customElement('voyant-graph-view')
export class VoyantGraphView extends VoyantGraphViewInteract {
    /* ────────────────────────────────────────────
       Node interaction
       ──────────────────────────────────────────── */

    private _onNodeClick(node: SimNode, e?: MouseEvent) {
        if (e?.shiftKey) {
            // Multi-select: toggle node in selection set
            const newSet = new Set(this._selectedNodeIds);
            if (newSet.has(node.id)) {
                newSet.delete(node.id);
            } else {
                newSet.add(node.id);
            }
            this._selectedNodeIds = newSet;
            const onlyId = [...newSet][0];
            this._selectedNode = newSet.size === 1 && onlyId ? this._simNodeMap.get(onlyId) || null : null;
        } else {
            // Single select
            this._selectedNode = node;
            this._selectedNodeIds = new Set([node.id]);
        }
        this.dispatchEvent(new CustomEvent('node-click', { detail: { node, selectedIds: this._selectedNodeIds } }));
    }

    private _onNodeDblClick(node: SimNode) {
        if (node.expanded) return;
        node.expanded = true;
        this.dispatchEvent(new CustomEvent('node-expand', {
            detail: { node, loadLinked: true },
            bubbles: true,
            composed: true,
        }));
        // Attempt API fetch for linked types
        this._expandNode(node);
    }

    private async _expandNode(node: SimNode) {
        try {
            const res = await fetch(`${this.apiUrl}/ontology/types/${encodeURIComponent(node.id)}/links`);
            if (!res.ok) return;
            const links: Array<{ name: string; source_type: string; target_type: string }> = await res.json();
            // Emit data so parent can merge into nodes/edges
            this.dispatchEvent(new CustomEvent('node-expanded', {
                detail: { parentNode: node, links },
                bubbles: true,
                composed: true,
            }));
        } catch (err) {
            // AC-13-002/005: fetch failure → `unavailable`, never a silently
            // un-expanded node (the children would render as a false empty).
            reportUnavailable(`GET /ontology/types/:id/links`, err);
        }
    }

    private _onNodeDragStart(node: SimNode, e: MouseEvent) {
        e.stopPropagation();
        this._draggingNode = node;
        const onMove = (ev: MouseEvent) => {
            // Convert screen coords to graph coords
            const rect = this._containerRef?.getBoundingClientRect();
            if (!rect) return;
            node.x = (ev.clientX - rect.left - this._panX) / this._zoom;
            node.y = (ev.clientY - rect.top - this._panY) / this._zoom;
            node.vx = 0;
            node.vy = 0;
        };
        const onUp = () => {
            this._draggingNode = null;
            window.removeEventListener('mousemove', onMove);
            window.removeEventListener('mouseup', onUp);
        };
        window.addEventListener('mousemove', onMove);
        window.addEventListener('mouseup', onUp);
    }

    /* ────────────────────────────────────────────
       Search
       ──────────────────────────────────────────── */

    private _onSearchInput(e: Event) {
        this._searchQuery = (e.target as HTMLInputElement).value;
    }

    private _isMatch(node: SimNode): boolean {
        if (!this._searchQuery) return true;
        const q = this._searchQuery.toLowerCase();
        return node.label.toLowerCase().includes(q) ||
               node.type.toLowerCase().includes(q) ||
               node.id.toLowerCase().includes(q);
    }

    /* ────────────────────────────────────────────
       Minimap
       ──────────────────────────────────────────── */

    private _renderMinimap() {
        if (this._simNodes.length === 0) return html``;

        // Compute bounds
        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
        for (const n of this._simNodes) {
            minX = Math.min(minX, n.x);
            minY = Math.min(minY, n.y);
            maxX = Math.max(maxX, n.x);
            maxY = Math.max(maxY, n.y);
        }
        const pad = 20;
        minX -= pad; minY -= pad; maxX += pad; maxY += pad;
        const gw = maxX - minX || 1;
        const gh = maxY - minY || 1;
        const scale = Math.min(MINIMAP_W / gw, MINIMAP_H / gh);

        return svg`
        <svg
            style="position:absolute;bottom:12px;right:12px;width:${MINIMAP_W}px;height:${MINIMAP_H}px;background:color-mix(in srgb, var(--vy-surface-card) 92%, transparent);border:1px solid var(--vy-border);border-radius:8px;box-shadow:0 2px 8px color-mix(in srgb, var(--vy-color-ink-default) 8%, transparent);pointer-events:none;z-index:var(--vy-zindex-sticky)"
            viewBox="0 0 ${MINIMAP_W} ${MINIMAP_H}"
        >
            ${this.edges.map(e => {
                const s = this._simNodeMap.get(e.source);
                const t = this._simNodeMap.get(e.target);
                if (!s || !t) return svg``;
                return svg`<line
                    x1="${(s.x - minX) * scale}" y1="${(s.y - minY) * scale}"
                    x2="${(t.x - minX) * scale}" y2="${(t.y - minY) * scale}"
                    stroke-width="0.5" style="stroke:var(--vy-border-hover)"
                />`;
            })}
            ${this._simNodes.map(n => svg`<circle
                cx="${(n.x - minX) * scale}" cy="${(n.y - minY) * scale}"
                r="2" style="fill:${this._getNodeColor(n)}"
            />`)}
            <!-- Viewport rectangle -->
            <rect
                x="${(-this._panX / this._zoom - minX) * scale}"
                y="${(-this._panY / this._zoom - minY) * scale}"
                width="${(this._canvasW / this._zoom) * scale}"
                height="${(this._canvasH / this._zoom) * scale}"
                fill="none" stroke-width="1" rx="1" style="stroke:var(--vy-brand)"
            />
        </svg>`;
    }

    /* ────────────────────────────────────────────
       Render
       ──────────────────────────────────────────── */

    render() {
        // Bump _tick to force re-render (we update it in rAF)
        void this._tick;

        const searchActive = this._searchQuery.length > 0;

        return html`
        <div
            id="graph-container"
            style="position:relative;width:100%;height:520px;background:var(--vy-surface-card-hover);border-radius:12px;overflow:hidden;z-index:var(--vy-zindex-base);cursor:${this._panning ? 'grabbing' : 'grab'}"
            @mousedown=${this._onContainerMouseDown}
        >
            <!-- Controls bar -->
            <div style="position:absolute;top:8px;left:8px;right:8px;display:flex;gap:6px;align-items:center;z-index:var(--vy-zindex-overlay);pointer-events:auto">
                <!-- Search -->
                <input
                    type="text"
                    placeholder="Search nodes..."
                    .value=${this._searchQuery}
                    @input=${this._onSearchInput}
                    style="flex:0 1 200px;padding:5px 10px;border:1px solid var(--vy-border);border-radius:6px;font-size:12px;background:var(--vy-surface-input);outline:none;font-family:Inter,sans-serif"
                />

                <!-- Layout toggle -->
                <button
                    @click=${() => {
                        this._layoutMode = this._layoutMode === 'force' ? 'hierarchical' : 'force';
                        if (this._layoutMode === 'hierarchical') this._applyHierarchicalLayout();
                    }}
                    style="padding:5px 10px;border:1px solid var(--vy-border);border-radius:6px;background:var(--vy-surface-input);font-size:11px;cursor:pointer;font-family:Inter,sans-serif;color:var(--vy-text-secondary)"
                    title="Toggle layout"
                >
                    ${this._layoutMode === 'force' ? '⚡ Force' : '🏗️ Tree'}
                </button>

                <!-- Zoom controls -->
                <button @click=${() => { this._zoom = Math.min(MAX_ZOOM, this._zoom * 1.25); }}
                    style="width:28px;height:28px;border:1px solid var(--vy-border);border-radius:6px;background:var(--vy-surface-input);font-size:14px;cursor:pointer;display:flex;align-items:center;justify-content:center">+</button>
                <span style="font-size:11px;color:var(--vy-text-secondary);min-width:40px;text-align:center;font-family:Inter,sans-serif">${(this._zoom * 100).toFixed(0)}%</span>
                <button @click=${() => { this._zoom = Math.max(MIN_ZOOM, this._zoom * 0.8); }}
                    style="width:28px;height:28px;border:1px solid var(--vy-border);border-radius:6px;background:var(--vy-surface-input);font-size:14px;cursor:pointer;display:flex;align-items:center;justify-content:center">−</button>
                <button @click=${() => this._zoomToFit()}
                    style="padding:5px 10px;border:1px solid var(--vy-border);border-radius:6px;background:var(--vy-surface-input);font-size:11px;cursor:pointer;font-family:Inter,sans-serif;color:var(--vy-text-secondary)"
                    title="Zoom to fit">⊞ Fit</button>

                <!-- Export buttons -->
                <button @click=${() => this._exportPNG()}
                    style="padding:5px 10px;border:1px solid var(--vy-border);border-radius:6px;background:var(--vy-surface-input);font-size:11px;cursor:pointer;font-family:Inter,sans-serif;color:var(--vy-text-secondary)"
                    title="Export as PNG">📷 PNG</button>
                <button @click=${() => this._exportSVG()}
                    style="padding:5px 10px;border:1px solid var(--vy-border);border-radius:6px;background:var(--vy-surface-input);font-size:11px;cursor:pointer;font-family:Inter,sans-serif;color:var(--vy-text-secondary)"
                    title="Export as SVG">📐 SVG</button>
            </div>

            <!-- Main graph canvas with zoom/pan transform -->
            <div
                style="position:absolute;top:0;left:0;width:100%;height:100%;transform-origin:0 0;transform:translate(${this._panX}px,${this._panY}px) scale(${this._zoom})"
            >
                <!-- SVG edges layer -->
                <svg style="position:absolute;top:0;left:0;width:${this._canvasW}px;height:${this._canvasH}px;pointer-events:none;overflow:visible">
                    ${this.edges.map(e => {
                        const s = this._simNodeMap.get(e.source);
                        const t = this._simNodeMap.get(e.target);
                        if (!s || !t) return svg``;

                        const dimmed = searchActive && (!this._isMatch(s) || !this._isMatch(t));

                        // Bezier curve: slight offset for visual curve
                        const dx = t.x - s.x;
                        const dy = t.y - s.y;
                        const mx = (s.x + t.x) / 2;
                        const my = (s.y + t.y) / 2;
                        // Perpendicular offset for curve
                        const len = Math.sqrt(dx * dx + dy * dy) || 1;
                        const offX = (-dy / len) * 15;
                        const offY = (dx / len) * 15;

                        return svg`
                        <path
                            d="M ${s.x} ${s.y} Q ${mx + offX} ${my + offY} ${t.x} ${t.y}"
                            fill="none"
                            stroke-width="2"
                            opacity="${dimmed ? 0.3 : 0.8}"
                            style="stroke:${dimmed ? 'var(--vy-border)' : 'var(--vy-border-hover)'}"
                        />
                        <text
                            x="${mx + offX * 0.5}" y="${my + offY * 0.5 - 4}"
                            text-anchor="middle"
                            font-size="9" font-family="Inter,sans-serif"
                            style="fill:${dimmed ? 'var(--vy-border)' : 'var(--vy-text-muted)'}"
                        >${e.label || ''}</text>
                        <!-- Arrowhead at target -->
                        <polygon
                            points="${t.x},${t.y - 14} ${t.x - 5},${t.y - 22} ${t.x + 5},${t.y - 22}"
                            opacity="${dimmed ? 0.3 : 0.8}"
                            style="fill:${dimmed ? 'var(--vy-border)' : 'var(--vy-border-hover)'}"
                        />`;
                    })}
                    <!-- Temporary edge during drag -->
                    ${this._edgeDragActive && this._edgeDragSourceId ? (() => {
                        const source = this._simNodeMap.get(this._edgeDragSourceId);
                        if (!source) return svg``;
                        const sr = this._nodeRadius(source);
                        const sx = source.x + sr;
                        const sy = source.y;
                        return svg`<line
                            x1="${sx}" y1="${sy}"
                            x2="${this._edgeDragX}" y2="${this._edgeDragY}"
                            stroke-width="2" stroke-dasharray="6 3" style="stroke:var(--vy-info)"
                        />`;
                    })() : ''}
                </svg>

                <!-- Nodes -->
                ${this._simNodes.map(node => {
                    const color = this._getNodeColor(node);
                    const r = this._nodeRadius(node);
                    const isSelected = this._selectedNode?.id === node.id || this._selectedNodeIds.has(node.id);
                    const matched = this._isMatch(node);
                    const dimmed = searchActive && !matched;

                    return html`
                    <div
                        class="graph-node"
                        data-node-id="${node.id}"
                        style="position:absolute;left:${node.x - r}px;top:${node.y - r}px;width:${r * 2}px;height:${r * 2}px;cursor:pointer;transition:transform 150ms;z-index:${isSelected ? 'var(--vy-zindex-sticky)' : 'var(--vy-zindex-base)'};opacity:${dimmed ? 0.2 : 1}"
                        @click=${(e: MouseEvent) => this._onNodeClick(node, e)}
                        @dblclick=${() => this._onNodeDblClick(node)}
                        @mousedown=${(e: MouseEvent) => this._onNodeDragStart(node, e)}
                        @mouseenter=${(e: Event) => { if (!dimmed) (e.currentTarget as HTMLElement).style.transform = 'scale(1.1)'; }}
                        @mouseleave=${(e: Event) => { (e.currentTarget as HTMLElement).style.transform = 'scale(1)'; }}
                    >
                        <div style="width:100%;height:100%;border-radius:50%;background:${color};${isSelected ? `box-shadow:0 0 0 4px color-mix(in srgb, ${color} 25%, transparent),0 0 0 2px var(--vy-info),0 4px 12px color-mix(in srgb, var(--vy-color-ink-default) 15%, transparent);` : 'box-shadow:0 2px 8px color-mix(in srgb, var(--vy-color-ink-default) 10%, transparent);'}display:flex;flex-direction:column;align-items:center;justify-content:center">
                            <div style="color:var(--vy-text-on-brand);font-size:${r > 35 ? '12' : '10'}px;font-weight:700;text-align:center;line-height:1.2;padding:4px">${node.label}</div>
                            ${node.size ? html`<div style="color:color-mix(in srgb, var(--vy-text-on-brand) 75%, transparent);font-size:9px">${node.size}</div>` : ''}
                        </div>
                        ${node.expanded ? html`<div style="position:absolute;top:-4px;right:-4px;width:10px;height:10px;border-radius:50%;background:var(--vy-success);border:2px solid var(--vy-text-on-brand)"></div>` : ''}
                        <!-- Output port (right) -->
                        <div
                            class="output-port"
                            style="position:absolute;right:-6px;top:50%;transform:translateY(-50%);width:12px;height:12px;border-radius:50%;background:var(--vy-info);border:2px solid var(--vy-text-on-brand);cursor:crosshair;z-index:var(--vy-zindex-base)"
                            @mousedown=${(e: MouseEvent) => this._onOutputPortMouseDown(node, e)}
                        ></div>
                        <!-- Input port (left) -->
                        <div
                            class="input-port"
                            style="position:absolute;left:-6px;top:50%;transform:translateY(-50%);width:12px;height:12px;border-radius:50%;background:${this._edgeDragHoverTarget === node.id ? 'var(--vy-success)' : 'var(--vy-text-muted)'};border:2px solid var(--vy-text-on-brand);z-index:var(--vy-zindex-base)"
                        ></div>
                    </div>`;
                })}
            </div>

            <!-- Minimap (SVG overlay, fixed position) -->
            ${this._renderMinimap()}

            <!-- Lasso rectangle -->
            ${this._lassoActive ? html`<div style="position:absolute;left:${Math.min(this._lassoStartX, this._lassoEndX)}px;top:${Math.min(this._lassoStartY, this._lassoEndY)}px;width:${Math.abs(this._lassoEndX - this._lassoStartX)}px;height:${Math.abs(this._lassoEndY - this._lassoStartY)}px;border:2px dashed var(--vy-info);background:color-mix(in srgb, var(--vy-info) 8%, transparent);border-radius:4px;pointer-events:none;z-index:var(--vy-zindex-dropdown)"></div>` : ''}

            <!-- Multi-select indicator -->
            ${this._selectedNodeIds.size > 1 ? html`<div style="position:absolute;top:44px;left:8px;background:var(--vy-info);color:var(--vy-text-on-brand);padding:4px 10px;border-radius:6px;font-size:11px;font-family:Inter,sans-serif;z-index:var(--vy-zindex-overlay)">${this._selectedNodeIds.size} nodes selected</div>` : ''}

            <!-- Legend -->
            <div style="position:absolute;bottom:12px;left:12px;background:var(--vy-surface-card);border:1px solid var(--vy-border);border-radius:8px;padding:8px 12px;box-shadow:0 2px 8px color-mix(in srgb, var(--vy-color-ink-default) 8%, transparent);z-index:var(--vy-zindex-sticky)">
                ${[...new Set(this.nodes.map(n => n.type))].map(t => html`
                <div style="display:flex;align-items:center;gap:6px;font-size:11px;color:var(--vy-text-secondary);margin:2px 0">
                    <div style="width:8px;height:8px;border-radius:50%;background:${TYPE_COLORS[t] || TYPE_COLORS.default}"></div>
                    ${t.replace(/_/g, ' ')}
                </div>`)}
            </div>

            <!-- Node count / status -->
            <div style="position:absolute;bottom:12px;left:50%;transform:translateX(-50%);font-size:10px;color:var(--vy-text-secondary);z-index:var(--vy-zindex-sticky);font-family:Inter,sans-serif">
                ${this._simNodes.length} nodes · ${this.edges.length} edges · ${this._layoutMode} layout
            </div>

            <!-- Empty state -->
            ${this._simNodes.length === 0 ? html`
            <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;height:100%;gap:8px">
                <div style="font-size:32px;opacity:0.2">🕸️</div>
                <div style="font-size:13px;color:var(--vy-text-secondary)">No data to visualize</div>
            </div>` : ''}
        </div>`;
    }
}
