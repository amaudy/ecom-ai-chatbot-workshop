# AI Chatbot Workshop — Slide Deck

Marp Markdown deck for the one-day, hands-on workshop on building an AI chat for a
Thai e-commerce channel (order status, delivery, products, pricing, promotions).

Single thesis, reinforced throughout: **the LLM orchestrates and phrases;
authoritative systems own the facts via tool calls — the worst failure is being
*confidently wrong*.**

## Files

| File | What it is |
|------|------------|
| `workshop.md` | The full deck (~44 slides), 11 parts, with presenter notes. |
| `theme.css` | Custom Marp theme — "Ink & Amber" (deep slate + warm amber/terracotta, Fraunces serif + IBM Plex Sans). |
| `one-diagram.md` | Standalone slide of THE core diagram (user → LLM decides → tool → fact → phrased answer), reused all day. ASCII + a Mermaid version. |
| `README.md` | This file. |

The deck ties to the demo repo (the `demo/` project: `get_order_status`,
`get_product_info`, `get_promotion`, etc.) — slides reference the `DEMO-*`
tickets so slides and code line up.

## Render with the Marp CLI

No install needed — `npx` fetches it. Run from inside `slides/`.

The custom theme must be registered with `--theme-set` (or `--theme`). The
front-matter selects it by name (`theme: workshop`, declared via
`/* @theme workshop */` at the top of `theme.css`).

```bash
# HTML (self-contained, opens in any browser)
npx @marp-cli/marp-cli workshop.md --theme-set theme.css -o workshop.html

# PDF (great leave-behind; includes the presenter notes via --notes if desired)
npx @marp-cli/marp-cli workshop.md --theme-set theme.css --pdf -o workshop.pdf

# PowerPoint, if you need it
npx @marp-cli/marp-cli workshop.md --theme-set theme.css --pptx -o workshop.pptx

# The standalone core diagram
npx @marp-cli/marp-cli one-diagram.md --theme-set theme.css -o one-diagram.html
npx @marp-cli/marp-cli one-diagram.md --theme-set theme.css --pdf -o one-diagram.pdf
```

Live preview while editing:

```bash
npx @marp-cli/marp-cli -s .          # serve this folder; open the printed URL
# or watch a single file:
npx @marp-cli/marp-cli workshop.md --theme-set theme.css -w -o workshop.html
```

## Render with the VS Code extension

1. Install **Marp for VS Code** (`marp-team.marp-vscode`).
2. Point it at the custom theme — add to your workspace `.vscode/settings.json`:

   ```json
   {
     "markdown.marp.themes": ["./slides/theme.css"]
   }
   ```

   (path relative to the workspace root; adjust if you open `slides/` directly).
3. Open `workshop.md` and click the preview icon. The front-matter `theme: workshop`
   is picked up automatically once the theme is registered.
4. Export via the command palette → **Marp: Export slide deck…** (HTML / PDF / PPTX).

## Presenter notes

Content-heavy slides carry presenter notes as HTML comments
(`<!-- … -->`) — Marp's presenter-notes convention.

- **HTML / PDF export:** the notes are embedded as `<!-- -->` comments and are
  visible in presenter mode / when exported with notes.
- **PowerPoint export** (`--pptx`): notes land in the slide's speaker-notes pane.
- **Presenter view:** open the HTML and press **`p`** (Marp's HTML presenter view)
  to see notes + next-slide preview on a second screen.

## Mermaid diagrams

`one-diagram.md` includes a Mermaid version of the core diagram, and the deck
favours pre-rendered **ASCII** diagrams (in `<div class="diagram">` blocks) so
they render everywhere with zero plugins.

- **VS Code (Marp for VS Code):** Mermaid renders in preview/export out of the box.
- **Marp CLI:** the base CLI does not render Mermaid — a `mermaid` code fence shows
  as a code block. To render it, use a Mermaid-enabled Marp setup (e.g. the
  `marp-cli` Mermaid plugin / a custom engine), or just rely on the ASCII versions,
  which are the load-bearing diagrams in this deck.

## Editing the theme

`theme.css` exposes its palette as CSS custom properties at the top
(`--ink`, `--amber`, `--terracotta`, …) — change those to retint the whole deck.
Useful slide classes (set per slide with `<!-- _class: name -->`):

| Class | Use |
|-------|-----|
| `lead` | Title / thesis slides (centered, large). |
| `divider` | Section-break slides. |
| `tight` | Dense slides with big comparison tables (smaller type). |

Inline helpers: `<div class="diagram">…</div>` (monospace ASCII diagram),
`<p class="rule">…</p>` (italic amber thesis stripe), `<p class="kicker">…</p>`
(small caps eyebrow on lead slides).
