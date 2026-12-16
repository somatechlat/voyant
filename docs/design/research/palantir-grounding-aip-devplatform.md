# Palantir Benchmark Research — AIP Suite + Foundry Developer Platform

**Status:** research notes (verified from palantir.com/docs/foundry, fetched 2026-12-15).
Feeds `docs/design/08-PALANTIR-BENCHMARK.md`. Honesty markers preserved: `[inferred]`, `[unverified]`.

**Verified renames (2026):** AIP Agent Studio → **AIP Chatbot Studio**; AIP Agents → **AIP Chatbots**;
"parameters" → **application state**; Workflow Builder → Workflow Lineage. New adjacent suites:
**Agent Stack** (Agent Builder / Agent Manager / Agent SDK), **AIP Threads**, **AI FDE**,
**AIP Document Intelligence**, **AIP Model Catalog**, **Palantir MCP / Ontology MCP**, pro-code agents.

## Screen inventory

| Screen | Purpose | Layout regions | Buttons & controls | Forms & fields | States | WHY | Sources |
|---|---|---|---|---|---|---|---|
| Chatbot Studio — Edit | Define chatbot behavior | Config tabs (Instructions, Application state, Retrieval context, Tools, LLM settings); test chat pane | Publish as Function; tool-mode selector (Prompted / Native tool calling) | Instructions (system prompt, Markdown); LLM model picker | Context-window overflow → new session prompt | Non-devs assemble LLM agents over Ontology data safely | /docs/foundry/chatbot-studio/core-concepts/ |
| Chatbot Studio — Tools picker | Grant capabilities | Tool list + per-tool config | Add tool: **Action**, **Object query**, **Function**, **Update application variable**, **Command**, **Request clarification** | Action tool: run automatically *or* after user confirmation; Object query: pick object types + allowed properties; Function: latest or pinned published version | — | Agent power scoped per-tool; confirm-before-write is the human gate | /tools/ |
| Chatbot Studio — Citations | Ground answers | Citations tab in Ontology context config | Global on/off; per-object-type click-behavior override | Citation formats: object key, objectTypeId+primaryKey, mediaSetKey+mediaItemKey(+page), external URL name+href; custom citation prompt | Sources dropdown per message; citation bubble → Object Explorer / PDF page / URL | Trust: see which record/page an answer came from | /citations/ |
| Chatbot Studio — View/chat | Consume + inspect | Message thread; Sources dropdown; **View reasoning** | View reasoning; session logging | — | Context-window error | Audit how an answer was reached | /session-logging/ |
| AIP Logic — canvas | No-code LLM workflow | Block canvas; inputs/outputs; debugger | Add block; publish; Global Branching | Blocks: **Use LLM**, **Apply action**, **Execute function**, **Loops**, **Conditionals** (typed branches), **Create variable** | Debugger step-by-block | Repeated ops decisions without code | /docs/foundry/logic/blocks/ |
| AIP Logic — Use LLM block | Configure LLM step | Prompt editor; tools dropdown; output schema | Insert variables `/`; pick tools (Apply actions, Call function, Query objects, Calculator); prompted→native upgrade notice | Prompt; model picker; output type | Upgrade message in Debugger | Prompt + tool scoping in one auditable unit; caveat: row/column security filters reads into prompt only — not output/edits | /blocks/ |
| AIP Logic — Evals/Debugger | Test during build | Evals sidebar; debugger; results | Run single case; **Run evaluation suite** / Save and run | — | Per-metric pass/fail | Iterate on failures without full runs | /aip-evals/run-suite/ |
| AIP Logic — Execution mode | Write semantics | Settings; Usage tab | **Enable staged write mode**; **Create action** (action type from function) | — | — | Staged writes: edits applied atomically at completion; toggle may bump major version | /logic/staged-writes/ |
| AIP Evals — Suite editor | Regression tests | Test-case table; targets panel | **Edit suite**; **Add target** (multi-target compare); Modify columns; + Add evaluator; **Ontology setup actions** (max 10 shared + 10/case) | Manual rows or **Object set**-backed cases (incl. linked objects); AIP star suggests test-case names | — | Setup actions run in per-test **Ontology simulation** — production untouched | /aip-evals/create-suite/ |
| AIP Evals — Evaluator config | Objectify quality | Evaluator column; objective config | Built-in or custom evaluator; map Actual/Expected; **Show reasoning** (LLM judge) | Built-ins: exact match family, Regex, Levenshtein, String length, Keyword checker, Object set contains/size, ranges, ROUGE, **LLM-as-a-judge**, **Ontology edits (LLM judge)**; custom fn returning Boolean/numeric struct | Case fails if any metric fails | Boolean Passing condition; numeric Goal + min/max thresholds | /create-suite/ |
| AIP Evals — Run config | Reproducible runs | Dialog (cog next to Run) | Target version (saved/published), branch selector, **Test multiple targets**, static-value switch | Input mapping; iterations 1–100 (15k exec cap); parallelism 10–100; run name + metadata | Rate-limit retries | **Run security**: Project-scoped (persisted, shareable) vs User-scoped (private, 24h) | /run-suite/ |
| AIP Evals — Results/compare | Regression gate | Metrics; per-case rows; recent-run card | Bug icon → debug (step-by-step execution); **compare to another run**; **View diff** toggle | — | passed/failed vs thresholds | Compare candidate vs baseline before shipping | /analyze-run-results/ |
| Agent Builder — definition | Declarative agents | Inputs; Pre-computed variables; Prompts; Tools; Session completion | `/` insert inputs/vars; no-code tool builder | Inputs (required/optional); variables (object-set filters, fn results, actions); **System prompt** + Initial user message; tools = functions/actions/queries | **Preview** runs pre-computed actions but applies NO Ontology edits | Structured outputs plug into pipelines; preview side-effect free | /agent-builder/core-concepts/ |
| Agent Manager — session debugging | Post-hoc investigation | Event timeline; event list; Preview (conversation) / Raw (context items) | Filter by event type/time; search payloads; pin timeline; Session info; **Trace** / **Logs** tabs | — | Inspect tool results & state at historical point | "Why did the agent do that?" answerable after the fact | /agent-manager/session-debugging/ |
| AIP Model Catalog | Pick & compare LLMs | Homepage grid; Model page; Comparison | Filters: lifecycle (**Experimental/Stable/Sunset/Deprecated**), type (Completion/Embedding/Vision), creator | Entity page: **Playground**, **How to use it**, context window, training cutoff | Unavailable models grayed | Multi-LLM lifecycle governance; Control Panel AIP settings enable/disable | /model-catalog/overview/ |
| AIP Assist sidebar | In-app help | Docked sidebar in any app | Open nav bar or `Cmd/Ctrl+Shift+U`; **Suggested actions** | Custom content sources admin | Answers vary by active app | Context-aware LLM help without leaving the app | /assist/overview/ |
| Pro-code agents | Code-first agents | Code repo from template; walkthrough | Publish (registers Ontology binding + agent API; exposed as **async function**); call from Workshop/OSDK/actions; trigger: Automate | Templates: Claude Agent SDK, OpenAI Agents SDK, Google ADK; OSDK + OMCP + Palantir MCP prefilled; **scoped permissions out of the box** | Develop on Global Branch w/o touching main | BYO agent framework with platform-native auth | /agents/overview/ |
| Developer Console | Host custom apps | App config sections | Create app; bootstrap TS/Py/Java; Marketplace install | Permissions; **Application restrictions**; **Ontology MCP** config (object types/action types/query fns as MCP tools); app metrics; OAuth clients; branching | — | Application restrictions = hard limit on external AI agents | /developer-console/overview/ , /ontology-mcp/ |
| Custom Endpoints | REST endpoints | Endpoint set workspace | Create set; define endpoints; **Publish and deploy** | Params/typing [inferred] | — | API-first consumption | /custom-endpoints/overview/ |
| Functions / OSDK surfaces | Pro-code blocks | Code Repos (TS v2/Py/Java), Code Workspaces (Jupyter/RStudio), VS Code + extension | Publish; run; preview/debug; unit+integration testing (`@osdk/unit-testing`); WebSocket/subscribe to Ontology changes | Function I/O signatures; staged-writes `Edits` declaration | — | Real editor/test/version ergonomics | /functions/overview/ |
| Palantir MCP | External AI IDEs on Foundry | MCP config in IDE (or VS Code AI tools) | Tools: search/modify Ontology, update Developer Console app, `preview_transform`, Platform API discovery + TS SDK scripts; **Tool search** | OAuth | MCP Inspector debugging (OMCP) | AI-assisted platform engineering, scoped + inspectable; scope split: Palantir MCP (build) vs OMCP (consume) | /palantir-mcp/overview/ |
| Foundry API toolkit | Programmatic access | REST reference | OAuth 2.0; per-endpoint **scopes** (builders can cap) | — | — | Stable, scoped, rate-limited APIs (10k req/min & 800 concurrent/user [unverified]) | /api/v2/general/overview/limits/ |
| AIP Threads | Ad-hoc LLM work | Thread list; doc drop zone; chat | Drag-drop docs; pick resources/chatbots; prompt | — | — | Zero-setup analysis over docs + agents | /threads/overview/ |

## Crux summary (permissions / human review / eval gating)

- **Tool grant:** per-agent typed tool picker; Object query scopes object types AND properties; functions track-latest or pin version; Action tools **auto-run or require user confirmation**. Tool calls execute under the *invoking user's* permissions.
- **Human review:** confirmation on Action tools; Automate "proposals for human review" for staged actions; staged writes atomic at end; eval setup actions in isolated Ontology simulations; Global Branching **approval policies** govern merges.
- **Eval gating:** per-metric thresholds → pass/fail; multi-target + version/branch targeting; diff view. **No documented hard gate blocking publish on failing evals** — process-level [unverified gap].

## Top 10 must-clone
1. Typed tool picker + per-tool scoping + confirm-before-write on Actions.
2. Evals: suite = cases + evaluators + targets; LLM-as-judge; thresholds; iterations for variance.
3. Run compare with diff view (visual regression gating).
4. Citations subsystem (Sources dropdown, typed citation tags, click-behavior overrides).
5. Logic block canvas (Use LLM / Apply action / Loops / typed Conditionals).
6. Staged writes + preview-without-side-effects.
7. Session debugging timeline (events, raw context, state-at-time, trace spans, logs).
8. Agent definition with inputs, pre-computed variables, structured "end after first valid output".
9. Scoped permissions out of the box + OMCP application restrictions.
10. Model Catalog lifecycle (experimental→stable→sunset→deprecated, playground, comparison).

## Gaps / uncertainties
- No verified automatic deployment gate (evals blocking publish) — Voyant's eval-gated activation is a genuine differentiator.
- Model Serving specifics (A/B, traffic split) [unverified]; docs cover Model Catalog + BYO model instead.
- Function editor tab labels, API endpoint-builder UI, media storage UI, webhook config screens [inferred] (titles only).
- Rate-limit figures third-party sourced [unverified].
