import { LitElement, html } from 'lit';
import { customElement, property, state } from 'lit/decorators.js';
import { tokenColor, tokenColorAlpha, tokenMonaco } from '../lib/design-tokens';

let monacoPromise: Promise<typeof import('monaco-editor')> | null = null;
function loadMonaco() {
    if (!monacoPromise) {
        monacoPromise = import('monaco-editor');
    }
    return monacoPromise;
}

@customElement('voyant-monaco-editor')
export class VoyantMonacoEditor extends LitElement {
    @property({ type: String }) value = '';
    @property({ type: String }) language = 'sql';
    @property({ type: String }) height = '300px';
    @property({ type: Boolean }) readOnly = false;
    @property({ type: String }) placeholder = '';

    @state() private _loading = true;
    private _editor: import('monaco-editor').editor.IStandaloneCodeEditor | null = null;
    private _container: HTMLElement | null = null;

    createRenderRoot() { return this; }

    async firstUpdated() {
        this._container = this.renderRoot.querySelector('.editor-container') as HTMLElement;
        if (!this._container) return;

        const monaco = await loadMonaco();

        monaco.editor.defineTheme('voyant-dark', {
            base: 'vs-dark',
            inherit: true,
            rules: [
                { token: 'keyword', foreground: tokenMonaco('--vy-brand'), fontStyle: 'bold' },
                { token: 'string', foreground: tokenMonaco('--vy-success') },
                { token: 'number', foreground: tokenMonaco('--vy-warning') },
                { token: 'comment', foreground: tokenMonaco('--vy-text-secondary'), fontStyle: 'italic' },
                { token: 'operator', foreground: tokenMonaco('--vy-info') },
                { token: 'type', foreground: tokenMonaco('--vy-viz-4') },
                { token: 'function', foreground: tokenMonaco('--vy-viz-8') },
            ],
            colors: {
                'editor.background': tokenColor('--vy-surface-page'),
                'editor.foreground': tokenColor('--vy-text-primary'),
                'editor.lineHighlightBackground': tokenColor('--vy-surface-card-hover'),
                'editor.selectionBackground': tokenColorAlpha('--vy-brand', 0.2),
                'editorCursor.foreground': tokenColor('--vy-brand'),
                'editorLineNumber.foreground': tokenColor('--vy-text-muted'),
                'editorLineNumber.activeForeground': tokenColor('--vy-text-secondary'),
                'editor.inactiveSelectionBackground': tokenColorAlpha('--vy-brand', 0.1),
                'editorWidget.background': tokenColor('--vy-surface-elevated'),
                'editorWidget.border': tokenColor('--vy-border'),
                'editorSuggestWidget.background': tokenColor('--vy-surface-elevated'),
                'editorSuggestWidget.border': tokenColor('--vy-border'),
                'editorSuggestWidget.selectedBackground': tokenColor('--vy-surface-card-hover'),
                'minimap.background': tokenColor('--vy-surface-page'),
            },
        });

        this._editor = monaco.editor.create(this._container, {
            value: this.value,
            language: this.language,
            theme: 'voyant-dark',
            readOnly: this.readOnly,
            minimap: { enabled: false },
            fontSize: 13,
            fontFamily: '"JetBrains Mono", "SF Mono", "Fira Code", monospace',
            fontLigatures: true,
            lineHeight: 22,
            padding: { top: 16, bottom: 16 },
            scrollBeyondLastLine: false,
            smoothScrolling: true,
            cursorBlinking: 'smooth',
            cursorSmoothCaretAnimation: 'on',
            renderLineHighlight: 'gutter',
            roundedSelection: true,
            bracketPairColorization: { enabled: true },
            automaticLayout: true,
            tabSize: 2,
            wordWrap: 'on',
            suggestOnTriggerCharacters: true,
            quickSuggestions: true,
        });

        this._editor.onDidChangeModelContent(() => {
            this.value = this._editor!.getValue();
            this.dispatchEvent(new CustomEvent('change', { detail: { value: this.value } }));
        });

        this._editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => {
            this.dispatchEvent(new CustomEvent('run', { detail: { value: this.value } }));
        });

        const ro = new ResizeObserver(() => this._editor?.layout());
        ro.observe(this._container);
        this._loading = false;
    }

    disconnectedCallback() {
        this._editor?.dispose();
        super.disconnectedCallback();
    }

    render() {
        if (this._loading) {
            return html`<div style="width:100%;height:${this.height};display:flex;align-items:center;justify-content:center;background:var(--vy-surface-page);border-radius:8px;border:1px solid var(--vy-border);color:var(--vy-text-secondary);font-size:13px">Loading editor...</div>`;
        }
        return html`
            <div class="editor-container" style="width:100%;height:${this.height};border-radius:8px;overflow:hidden;border:1px solid var(--vy-border)"></div>
        `;
    }
}
