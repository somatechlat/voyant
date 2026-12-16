# Research — Best-in-class Dashboard UX (for the Voyant console)

**Date:** 2026-12-15 · **Purpose:** evidence base for the mockup-gallery layout redesign
(collapsible panes, notifications inbox, object commenting). Feeds `docs/design/mockups/` and
`05-MOTION-INTERACTION.md`. Verified from fetched sources only.

## 1. Layout architecture — canvas center, panes around (Databricks Lakeflow Designer)

Lakeflow Designer's editor: *"The canvas sits in the middle, with panes around it for browsing,
configuring, and checking your work"* — header/toolbar top, browser left, config right, checks
bottom. **Voyant adoption:** sidebar (browse) + object canvas (center) + detail panel (configure/
inspect) + agent sheet (bottom). All panes collapsible — the canvas always wins the space.
Source: docs.databricks.com/aws/en/designer/interface.

## 2. Impact-before-change (Databricks Catalog Explorer lineage)

Every object carries a **Lineage tab** listing jobs/pipelines/queries/dashboards that consume it —
*"assess the impact before you change a shared asset"*. Tabular **and** graph views; time-period
switching for lineage history. **Voyant adoption:** the right detail panel's lineage block lists
consumers with blast-radius counts before any edit/promotion (screens 04/05/09).
Sources: databricks.com/blog/accelerating-discovery-unity-catalog-revamped-catalog-explorer ·
docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage.

## 3. Comments on objects & columns — with human review of AI drafts

Unity Catalog: **AI-generated comments** on tables/columns — *"review each one, and save only the
accurate"*. Atlan: two-way comment/description sync with Databricks (descriptions land as DBMS
COMMENTs). Adoption lesson (Atlan vs Alation, fastero.com): analysts start *"bookmarking assets and
leaving comments on columns"* when the UX feels right — comments drive governance adoption.
**Voyant adoption:** comment threads on ontology objects/properties with **agent-drafted comments
requiring human review before save** (our thesis, same pattern as AI comments). Mention + resolve.
Sources: docs.databricks.com/aws/en/comments/ai-comments · docs.atlan.com (push-description) ·
fastero.com/blog/atlan-vs-alation-data-catalogs-compared.

## 4. Shell & panels (IBM Carbon)

- **UI shell:** primary header + collapsible left panel + **header panels** for global services
  (notifications, account). Consistent across products. → Voyant: topbar hosts the **Inbox** panel.
- **SidePanel:** slide-in with title + action toolbar; primary actions as bottom buttons. → Voyant
  detail panel contract (head with title + collapse toggle, actions at bottom).
- **Buttons:** label left-aligned; **icon + label buttons carry the icon**, header utilities are
  icon buttons with accessible names. *"Icons provide cognitive shortcuts"* — flat icons + text.
Sources: carbondesignsystem.com (UI shell, SidePanel, Button, UI icons).

## 5. Observability dashboards (Grafana / Datadog / Linear)

- RED-method dashboards as alerting/SLA proxies; stat tiles + panel grids + shared selectors.
- Grafana began its biggest UI refresh since v7 (Nov 2026) — modern shell, cleaner chrome.
- Notification discipline: severity + ack/silence/group-by; a single **inbox** beats scattered dots.
**Voyant adoption:** KPI strips = stat tiles; the **Inbox** aggregates approvals · alerts · receipts
· degradations · mentions in one place with severity grouping and one-click ack.
Sources: grafana.com/docs (best practices) · infoq.com (Grafana UI refresh).

## 6. Directives from the principal (2026-12-15)

1. Right panel = system/case detail; agent = floating draggable bubble → bottom slider sheet.
2. ALL panes collapsible (sidebar → icon rail · detail → strip · sheet → peek) — space belongs
   to the canvas unless the human opens a pane.
3. Buttons: flat icons WITH text; data indicators + notifications clear in an inbox.
4. Commenting areas on ontology objects (Databricks/Atlan pattern) are in scope.
