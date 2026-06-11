---
marp: true
theme: workshop
paginate: false
footer: 'The one diagram · reused all day'
---

<!-- ================================================================ -->
<!-- THE core diagram. Print it, pin it on the wall, point at it      -->
<!-- whenever anyone asks "where does X live?". Renders as ASCII       -->
<!-- everywhere (no plugin needed). A Mermaid version follows for      -->
<!-- the VS Code extension / mermaid-enabled CLI.                      -->
<!-- ================================================================ -->

# The one diagram

<div class="diagram">
   ┌──────────────┐
   │ User message │   "Where is my order #TH-10432?"
   └──────┬───────┘
          ▼
   ┌──────────────┐    1 · The LLM <b>ORCHESTRATES</b>
   │  LLM decides │      It does not know the answer — it decides
   │  (Claude)    │      which tool can get it.
   └──────┬───────┘
          ▼  tool_use: get_order_status(order_id="TH-10432")
   ┌──────────────┐    2 · The SYSTEM <b>owns the FACT</b>
   │ tool call →  │      The authoritative source returns
   │ order system │      structured, current data.
   └──────┬───────┘
          ▼  { status: "out_for_delivery", eta: "2026-06-27" }
   ┌──────────────┐    3 · The LLM <b>PHRASES</b>
   │  LLM phrases │      It states only what the tool returned.
   │  the answer  │      Nothing invented.
   └──────┬───────┘
          ▼
   "Your order is out for delivery, arriving tomorrow (27 Jun)."
</div>

<p class="rule">The LLM orchestrates and phrases. Authoritative systems own the facts, via tool calls. The worst failure is being <em>confidently wrong</em>.</p>

<!-- This is the spine of the entire day. Every later view — the request path, the agent loop in code, the eval that checks the tool call, the Datadog trace — is this same flow seen from a different angle. -->

---

<!-- _class: divider -->

# Mermaid alternative

<p>The same flow as a Mermaid block — renders in the <strong>Marp for VS Code</strong> extension, or via the CLI with a Mermaid plugin (see README). Plain CLI shows it as a code block.</p>

```mermaid
flowchart TD
    U["User message<br/>'Where is my order #TH-10432?'"]
    D["LLM decides (Claude)<br/><b>ORCHESTRATES</b> — picks a tool"]
    T["Tool call → order system<br/><b>owns the FACT</b>"]
    P["LLM phrases the answer<br/><b>PHRASES</b> — only tool facts"]
    A["'Out for delivery, arriving tomorrow (27 Jun).'"]

    U --> D
    D -->|"get_order_status(order_id='TH-10432')"| T
    T -->|"{status:'out_for_delivery', eta:'2026-06-27'}"| P
    P --> A
```
