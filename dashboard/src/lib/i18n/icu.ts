/**
 * ICU MessageFormat formatter — SR-02/SR-03/SR-04 of VOYANT-DESIGN-07.
 *
 * All translatable strings are ICU messages with named placeholders. This
 * formatter implements the message grammar the platform catalog uses:
 *
 *   - literal text with ICU quoting ('{' '}' '#' '<' and '' for a quote)
 *   - simple arguments:              {actor}
 *   - number arguments:              {count, number} · {ratio, number, percent}
 *                                     · {amount, number, currency} (USD)
 *                                     · {n, number, integer}
 *   - date/time arguments:           {at, date, short|medium|long|full}
 *                                     · {at, time, …} · {at, datetime, …}
 *   - plural (cardinal, offset):     {count, plural, offset:1 =0 {…} one {…} other {…}}
 *     `#` inside a plural body renders (value − offset) with the locale's
 *     number format; zero selects `other` unless an `=0` exact form exists
 *     (SR-03 / IC-05 — zero is never assumed to mean "none" in copy).
 *   - select:                        {state, select, denied {…} other {…}}
 *
 * Plural categories come from `Intl.PluralRules` for the active locale, so
 * word order and inflection are never assembled by concatenation (SR-02).
 * Unknown categories fall back to the `other` form, which every plural and
 * select message must carry.
 */

export type MessageValue = string | number | boolean | Date | null | undefined;

interface TextNode {
    type: 'text';
    value: string;
}

interface ArgNode {
    type: 'arg';
    name: string;
    format: 'string' | 'number' | 'date' | 'time' | 'datetime';
    style?: string;
}

interface BranchNode {
    type: 'plural' | 'select';
    name: string;
    offset: number;
    options: Map<string, MessageNode[]>;
}

type MessageNode = TextNode | ArgNode | BranchNode;

const ESCAPES: Record<string, string> = { '{': '{', '}': '}', '#': '#', '<': '<' };

/** Sentinel marking a literal `#` written as `'#` — removed in the final pass. */
const LITERAL_HASH = '\u0000';

const cache = new Map<string, MessageNode[]>();

/** Parse a message body starting just after its opening `{` … see `parseMessage`. */
function parseNodes(message: string, pos: number, terminator: '}' | null): { nodes: MessageNode[]; end: number } {
    const nodes: MessageNode[] = [];
    let text = '';

    const flush = () => {
        if (text) {
            nodes.push({ type: 'text', value: text });
            text = '';
        }
    };

    while (pos < message.length) {
        const char = message[pos];

        if (terminator && char === terminator) {
            flush();
            return { nodes, end: pos };
        }

        if (char === "'") {
            const next = message[pos + 1];
            if (next === "'") {
                text += "'";
                pos += 2;
                continue;
            }
            if (next !== undefined && next in ESCAPES) {
                text += next === '#' ? LITERAL_HASH : ESCAPES[next];
                pos += 2;
                continue;
            }
            // Lenient back-compat: a lone apostrophe in natural text.
            text += "'";
            pos += 1;
            continue;
        }

        if (char === '{') {
            flush();
            const arg = parseArgument(message, pos + 1);
            nodes.push(arg.node);
            pos = arg.end + 1;
            continue;
        }

        text += char;
        pos += 1;
    }

    flush();
    return { nodes, end: pos };
}

/** Parse the inside of an argument, starting after `{`. */
function parseArgument(message: string, pos: number): { node: MessageNode; end: number } {
    let name = '';
    while (pos < message.length && message[pos] !== ',' && message[pos] !== '}') {
        name += message[pos];
        pos += 1;
    }
    name = name.trim();

    if (message[pos] !== ',') {
        return { node: { type: 'arg', name, format: 'string' }, end: pos };
    }

    pos += 1; // consume the first comma
    let kind = '';
    while (pos < message.length && message[pos] !== ',' && message[pos] !== '}') {
        kind += message[pos];
        pos += 1;
    }
    kind = kind.trim();

    let style: string | undefined;
    if (message[pos] === ',') {
        pos += 1;
        style = '';
        while (pos < message.length && message[pos] !== '}') {
            style += message[pos];
            pos += 1;
        }
        style = style.trim() || undefined;
    }

    if (kind === 'plural' || kind === 'select') {
        // Branch syntax: the rest until the matching `}` is option text.
        const body = parseBranchBody(message, pos, kind === 'plural' ? 1 : 0);
        return {
            node: { type: kind, name, offset: body.offset, options: body.options },
            end: body.end,
        };
    }

    const format = (['number', 'date', 'time', 'datetime'].includes(kind) ? kind : 'string') as ArgNode['format'];
    return { node: { type: 'arg', name, format, style }, end: pos };
}

/** Parse `offset:N key {…} key {…}` option bodies up to the closing `}`. */
function parseBranchBody(
    message: string,
    pos: number,
    defaultOffset: number,
): { options: Map<string, MessageNode[]>; offset: number; end: number } {
    const options = new Map<string, MessageNode[]>();
    let offset = defaultOffset;

    while (pos < message.length && message.charAt(pos) !== '}') {
        if (/\s/.test(message.charAt(pos))) {
            pos += 1;
            continue;
        }

        let key = '';
        while (pos < message.length && message.charAt(pos) !== '{' && !/\s/.test(message.charAt(pos))) {
            key += message.charAt(pos);
            pos += 1;
        }

        if (key.startsWith('offset:')) {
            offset = Number.parseInt(key.slice('offset:'.length), 10) || 0;
            continue;
        }

        while (pos < message.length && /\s/.test(message.charAt(pos))) pos += 1;
        if (message.charAt(pos) !== '{') break;

        const body = parseNodes(message, pos + 1, '}');
        options.set(key, body.nodes);
        pos = body.end + 1;
    }

    return { options, offset, end: pos };
}

function compile(message: string): MessageNode[] {
    let nodes = cache.get(message);
    if (!nodes) {
        nodes = parseNodes(message, 0, null).nodes;
        cache.set(message, nodes);
    }
    return nodes;
}

function formatNumberValue(value: number, locale: string, style?: string): string {
    if (style === 'percent') {
        return new Intl.NumberFormat(locale, { style: 'percent' }).format(value);
    }
    if (style === 'currency') {
        return new Intl.NumberFormat(locale, { style: 'currency', currency: 'USD' }).format(value);
    }
    if (style === 'integer') {
        return new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(value);
    }
    return new Intl.NumberFormat(locale).format(value);
}

function toDate(value: MessageValue): Date {
    if (value instanceof Date) return value;
    if (typeof value === 'number') return new Date(value);
    return new Date(String(value ?? ''));
}

function formatArgument(node: ArgNode, params: Record<string, MessageValue>, locale: string): string {
    const value = params[node.name];
    if (value === null || value === undefined) return '';
    switch (node.format) {
        case 'number': {
            const num = typeof value === 'number' ? value : Number(value);
            return formatNumberValue(Number.isFinite(num) ? num : 0, locale, node.style);
        }
        case 'date':
            return new Intl.DateTimeFormat(locale, { dateStyle: (node.style as 'short' | 'medium' | 'long' | 'full') || 'medium' }).format(toDate(value));
        case 'time':
            return new Intl.DateTimeFormat(locale, { timeStyle: (node.style as 'short' | 'medium' | 'long' | 'full') || 'short' }).format(toDate(value));
        case 'datetime':
            return new Intl.DateTimeFormat(locale, {
                dateStyle: (node.style as 'short' | 'medium' | 'long' | 'full') || 'medium',
                timeStyle: 'short',
            }).format(toDate(value));
        default:
            return String(value);
    }
}

function formatNodes(
    nodes: MessageNode[],
    params: Record<string, MessageValue>,
    locale: string,
    pluralValue: number | null,
    pluralOffset: number,
): string {
    let out = '';
    for (const node of nodes) {
        if (node.type === 'text') {
            let value = node.value;
            if (pluralValue !== null) {
                value = value.split('#').join(formatNumberValue(pluralValue - pluralOffset, locale));
            }
            out += value;
            continue;
        }
        if (node.type === 'arg') {
            out += formatArgument(node, params, locale);
            continue;
        }

        const raw = params[node.name];
        if (node.type === 'plural') {
            const count = typeof raw === 'number' ? raw : Number(raw ?? 0);
            const exact = node.options.get(`=${count}`);
            const category = new Intl.PluralRules(locale, { type: 'cardinal' }).select(count - node.offset);
            const branch = exact ?? node.options.get(category) ?? node.options.get('other') ?? [];
            out += formatNodes(branch, params, locale, count, node.offset);
        } else {
            const key = String(raw ?? '');
            const branch = node.options.get(key) ?? node.options.get('other') ?? [];
            out += formatNodes(branch, params, locale, pluralValue, pluralOffset);
        }
    }
    return out;
}

/**
 * Format one ICU message for `locale`.
 *
 * `other` is the required fallback for every plural/select, so a missing
 * category can never render an empty string.
 */
export function formatIcu(message: string, params: Record<string, MessageValue> = {}, locale = 'es-EC'): string {
    return formatNodes(compile(message), params, locale, null, 0).split(LITERAL_HASH).join('#');
}
