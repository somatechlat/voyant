/**
 * design-tokens — runtime access to the generated design-token projection
 * (AC-00-008: dark/light themes use only named tokens from
 * docs/design/tokens/voyant-tokens.json; zero raw hex in dashboard/src).
 *
 * CSS contexts consume tokens directly as `var(--vy-…)`. JS color consumers —
 * echarts options, canvas 2D, Monaco themes — need the value itself, so this
 * module resolves a `--vy-*` name through the cascade at CALL time: every read
 * sees the active theme (`lib/auth.ts` flips `data-theme` on the document
 * root), so a re-render after a theme flip picks up the new values.
 *
 * Never hand-write a color here or at a call site: a fallback is another named
 * token, and alpha variants derive from the named token's value.
 */

/** A generated design-token custom-property name (styles/generated/tokens.css). */
export type DesignToken = `--vy-${string}`;

/**
 * Computed value of one design token on the document root.
 *
 * Call at render/draw time — not at module load — so the active theme's
 * value is always the one resolved. Empty string only if the name is not
 * part of the generated projection.
 */
export function tokenColor(name: DesignToken): string {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

/**
 * `rgba()` form of a named token at the given alpha (0–1), derived from the
 * token's value at call time. If the token value is not a parseable hex color,
 * the token value itself is returned unchanged (still a named token, never a
 * literal).
 */
export function tokenColorAlpha(name: DesignToken, alpha: number): string {
    const value = tokenColor(name);
    const hex = value.replace('#', '');
    const full = hex.length === 3 ? hex.split('').map((c) => c + c).join('') : hex;
    if (!/^[0-9a-fA-F]{6}$/.test(full)) return value;
    const r = parseInt(full.slice(0, 2), 16);
    const g = parseInt(full.slice(2, 4), 16);
    const b = parseInt(full.slice(4, 6), 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

/**
 * Monaco theme-rule form of a named token: `#`-less hex, as ITokenThemeRule
 * `foreground` expects. Falls back to the token value itself.
 */
export function tokenMonaco(name: DesignToken): string {
    return tokenColor(name).replace('#', '');
}

/**
 * Resolve a color value that may be a `var(--vy-…)` reference to its computed
 * value — for consumers outside the CSS cascade (serialized SVG exports,
 * canvas fills). Anything else is returned unchanged.
 */
export function resolveColor(value: string): string {
    const match = /^var\((--vy-[\w-]+)\)$/.exec(value.trim());
    return match ? tokenColor(match[1] as DesignToken) : value;
}
