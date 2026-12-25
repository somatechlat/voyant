// Structural split (650-line rule): members moved verbatim from voyant-graph-view.ts.

import type { GraphNode, SimNode } from './voyant-graph-view-types';
import { MAX_ZOOM, MIN_ZOOM, TYPE_COLORS } from './voyant-graph-view-types';
import { VoyantGraphViewSim } from './voyant-graph-view-sim';
import { resolveColor, tokenColor } from '../lib/design-tokens';

export class VoyantGraphViewInteract extends VoyantGraphViewSim {
    protected _onContainerMouseDown = (e: MouseEvent) => {
        // Only act on empty space (not on a node)
        if ((e.target as HTMLElement).closest('.graph-node')) return;

        if (e.shiftKey) {
            // Lasso selection: draw rectangle
            this._lassoActive = true;
            const rect = this._containerRef?.getBoundingClientRect();
            if (!rect) return;
            this._lassoStartX = e.clientX - rect.left;
            this._lassoStartY = e.clientY - rect.top;
            this._lassoEndX = this._lassoStartX;
            this._lassoEndY = this._lassoStartY;

            const onMove = (ev: MouseEvent) => {
                if (!this._lassoActive) return;
                this._lassoEndX = ev.clientX - rect.left;
                this._lassoEndY = ev.clientY - rect.top;
            };
            const onUp = () => {
                if (this._lassoActive) {
                    this._applyLassoSelection();
                    this._lassoActive = false;
                }
                window.removeEventListener('mousemove', onMove);
                window.removeEventListener('mouseup', onUp);
            };
            window.addEventListener('mousemove', onMove);
            window.addEventListener('mouseup', onUp);
            return;
        }

        // Pan mode
        this._panning = true;
        this._panStartX = e.clientX;
        this._panStartY = e.clientY;
        this._panStartPanX = this._panX;
        this._panStartPanY = this._panY;
        const onMove = (ev: MouseEvent) => {
            if (!this._panning) return;
            this._panX = this._panStartPanX + (ev.clientX - this._panStartX);
            this._panY = this._panStartPanY + (ev.clientY - this._panStartY);
        };
        const onUp = () => {
            this._panning = false;
            window.removeEventListener('mousemove', onMove);
            window.removeEventListener('mouseup', onUp);
        };
        window.addEventListener('mousemove', onMove);
        window.addEventListener('mouseup', onUp);
    };

    private _applyLassoSelection() {
        // Convert screen lasso coords to graph coords
        const x1 = (Math.min(this._lassoStartX, this._lassoEndX) - this._panX) / this._zoom;
        const y1 = (Math.min(this._lassoStartY, this._lassoEndY) - this._panY) / this._zoom;
        const x2 = (Math.max(this._lassoStartX, this._lassoEndX) - this._panX) / this._zoom;
        const y2 = (Math.max(this._lassoStartY, this._lassoEndY) - this._panY) / this._zoom;

        const selected = new Set<string>();
        for (const node of this._simNodes) {
            if (node.x >= x1 && node.x <= x2 && node.y >= y1 && node.y <= y2) {
                selected.add(node.id);
            }
        }
        this._selectedNodeIds = selected;
        const selectedId = [...selected][0];
        this._selectedNode = selected.size === 1 && selectedId ? this._simNodeMap.get(selectedId) || null : null;
        this.dispatchEvent(new CustomEvent('selection-change', { detail: { selectedIds: selected } }));
    }

    /* ────────────────────────────────────────────
       Edge creation by drag
       ──────────────────────────────────────────── */

    protected _onOutputPortMouseDown(node: SimNode, e: MouseEvent) {
        e.stopPropagation();
        this._edgeDragActive = true;
        this._edgeDragSourceId = node.id;
        const rect = this._containerRef?.getBoundingClientRect();
        if (!rect) return;

        const onMove = (ev: MouseEvent) => {
            this._edgeDragX = (ev.clientX - rect.left - this._panX) / this._zoom;
            this._edgeDragY = (ev.clientY - rect.top - this._panY) / this._zoom;
            // Check if hovering over an input port
            const target = document.elementFromPoint(ev.clientX, ev.clientY);
            this._edgeDragHoverTarget = target?.closest('.graph-node')?.getAttribute('data-node-id') || '';
        };
        const onUp = () => {
            if (this._edgeDragActive && this._edgeDragHoverTarget && this._edgeDragHoverTarget !== this._edgeDragSourceId) {
                // Check for duplicate edge
                const exists = this.edges.some(e =>
                    (e.source === this._edgeDragSourceId && e.target === this._edgeDragHoverTarget) ||
                    (e.target === this._edgeDragSourceId && e.source === this._edgeDragHoverTarget)
                );
                if (!exists) {
                    this.dispatchEvent(new CustomEvent('edge-create', {
                        detail: { source: this._edgeDragSourceId, target: this._edgeDragHoverTarget },
                        bubbles: true,
                        composed: true,
                    }));
                }
            }
            this._edgeDragActive = false;
            this._edgeDragSourceId = '';
            this._edgeDragHoverTarget = '';
            window.removeEventListener('mousemove', onMove);
            window.removeEventListener('mouseup', onUp);
        };
        window.addEventListener('mousemove', onMove);
        window.addEventListener('mouseup', onUp);
    }

    /* ────────────────────────────────────────────
       Export to PNG/SVG
       ──────────────────────────────────────────── */

    protected async _exportPNG() {
        const svgEl = this._buildExportSVG();
        const svgData = new XMLSerializer().serializeToString(svgEl);
        const canvas = document.createElement('canvas');
        const scale = 2; // 2x for retina
        canvas.width = this._canvasW * scale;
        canvas.height = this._canvasH * scale;
        const ctx = canvas.getContext('2d')!;
        ctx.scale(scale, scale);
        const img = new Image();
        const blob = new Blob([svgData], { type: 'image/svg+xml;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        return new Promise<void>((resolve) => {
            img.onload = () => {
                ctx.fillStyle = tokenColor('--vy-surface-card-hover');
                ctx.fillRect(0, 0, this._canvasW, this._canvasH);
                ctx.drawImage(img, 0, 0, this._canvasW, this._canvasH);
                URL.revokeObjectURL(url);
                canvas.toBlob((pngBlob) => {
                    if (pngBlob) {
                        const a = document.createElement('a');
                        a.href = URL.createObjectURL(pngBlob);
                        a.download = 'voyant-graph.png';
                        a.click();
                        URL.revokeObjectURL(a.href);
                    }
                    resolve();
                }, 'image/png');
            };
            img.src = url;
        });
    }

    protected _exportSVG() {
        const svgEl = this._buildExportSVG();
        const svgData = new XMLSerializer().serializeToString(svgEl);
        const blob = new Blob([svgData], { type: 'image/svg+xml;charset=utf-8' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = 'voyant-graph.svg';
        a.click();
        URL.revokeObjectURL(a.href);
    }

    private _buildExportSVG(): SVGSVGElement {
        // Compute bounds
        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
        for (const n of this._simNodes) {
            const r = this._nodeRadius(n);
            minX = Math.min(minX, n.x - r);
            minY = Math.min(minY, n.y - r);
            maxX = Math.max(maxX, n.x + r);
            maxY = Math.max(maxY, n.y + r);
        }
        const pad = 40;
        const w = (maxX - minX + pad * 2) || this._canvasW;
        const h = (maxY - minY + pad * 2) || this._canvasH;
        const ox = minX - pad;
        const oy = minY - pad;

        const ns = 'http://www.w3.org/2000/svg';
        const svgEl = document.createElementNS(ns, 'svg');
        svgEl.setAttribute('xmlns', ns);
        svgEl.setAttribute('width', String(w));
        svgEl.setAttribute('height', String(h));
        svgEl.setAttribute('viewBox', `${ox} ${oy} ${w} ${h}`);

        // Background
        const bg = document.createElementNS(ns, 'rect');
        bg.setAttribute('x', String(ox));
        bg.setAttribute('y', String(oy));
        bg.setAttribute('width', String(w));
        bg.setAttribute('height', String(h));
        bg.setAttribute('fill', tokenColor('--vy-surface-card-hover'));
        svgEl.appendChild(bg);

        // Edges
        for (const edge of this.edges) {
            const s = this._simNodeMap.get(edge.source);
            const t = this._simNodeMap.get(edge.target);
            if (!s || !t) continue;
            const dx = t.x - s.x;
            const dy = t.y - s.y;
            const len = Math.sqrt(dx * dx + dy * dy) || 1;
            const offX = (-dy / len) * 15;
            const offY = (dx / len) * 15;
            const mx = (s.x + t.x) / 2;
            const my = (s.y + t.y) / 2;
            const path = document.createElementNS(ns, 'path');
            path.setAttribute('d', `M ${s.x} ${s.y} Q ${mx + offX} ${my + offY} ${t.x} ${t.y}`);
            path.setAttribute('fill', 'none');
            path.setAttribute('stroke', tokenColor('--vy-border-hover'));
            path.setAttribute('stroke-width', '2');
            svgEl.appendChild(path);
            if (edge.label) {
                const text = document.createElementNS(ns, 'text');
                text.setAttribute('x', String(mx + offX * 0.5));
                text.setAttribute('y', String(my + offY * 0.5 - 4));
                text.setAttribute('text-anchor', 'middle');
                text.setAttribute('fill', tokenColor('--vy-text-muted'));
                text.setAttribute('font-size', '9');
                text.setAttribute('font-family', 'Inter,sans-serif');
                text.textContent = edge.label;
                svgEl.appendChild(text);
            }
        }

        // Nodes
        for (const node of this._simNodes) {
            const r = this._nodeRadius(node);
            const color = this._getNodeColor(node);
            const circle = document.createElementNS(ns, 'circle');
            circle.setAttribute('cx', String(node.x));
            circle.setAttribute('cy', String(node.y));
            circle.setAttribute('r', String(r));
            circle.setAttribute('fill', resolveColor(color));
            svgEl.appendChild(circle);
            const text = document.createElementNS(ns, 'text');
            text.setAttribute('x', String(node.x));
            text.setAttribute('y', String(node.y + 4));
            text.setAttribute('text-anchor', 'middle');
            text.setAttribute('fill', tokenColor('--vy-text-on-brand'));
            text.setAttribute('font-size', String(r > 35 ? '12' : '10'));
            text.setAttribute('font-weight', '700');
            text.setAttribute('font-family', 'Inter,sans-serif');
            text.textContent = node.label;
            svgEl.appendChild(text);
        }

        return svgEl;
    }

    protected _zoomToFit() {
        if (this._simNodes.length === 0) {
            this._zoom = 1;
            this._panX = 0;
            this._panY = 0;
            return;
        }
        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
        for (const n of this._simNodes) {
            const r = this._nodeRadius(n);
            minX = Math.min(minX, n.x - r);
            minY = Math.min(minY, n.y - r);
            maxX = Math.max(maxX, n.x + r);
            maxY = Math.max(maxY, n.y + r);
        }
        const graphW = maxX - minX || 1;
        const graphH = maxY - minY || 1;
        const pad = 40;
        const scaleX = (this._canvasW - pad * 2) / graphW;
        const scaleY = (this._canvasH - pad * 2) / graphH;
        this._zoom = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, Math.min(scaleX, scaleY)));
        const centerX = (minX + maxX) / 2;
        const centerY = (minY + maxY) / 2;
        this._panX = this._canvasW / 2 - centerX * this._zoom;
        this._panY = this._canvasH / 2 - centerY * this._zoom;
    }

    /* ────────────────────────────────────────────
       Helpers
       ──────────────────────────────────────────── */

    protected _getNodeColor(node: GraphNode): string {
        return node.color || TYPE_COLORS[node.label] || TYPE_COLORS[node.type] || TYPE_COLORS['default'] || 'var(--vy-viz-1)';
    }

    protected _nodeRadius(node: GraphNode): number {
        return Math.max(28, Math.min(50, (node.size || 10) * 2 + 20));
    }

}
