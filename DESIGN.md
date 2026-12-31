---
name: Workflow Factory
description: Near-white pages, black text and thin borders, with one pale tint for each type of thing.
colors:
  ground: "#FCFCFC"
  panel: "#FFFFFF"
  surface: "#F5F5F5"
  border: "rgb(10 10 10 / 0.1)"
  ink: "#171717"
  quiet: "#6B6B6B"
  workflow-fill: "#EAF1FD"
  workflow-border: "#CFDFF7"
  workflow-text: "#163F6B"
  workflow-quiet: "#4A6A8F"
  workflow-mark: "#2F6DB5"
  component-fill: "#FCEBE1"
  component-border: "#F2D2BF"
  component-text: "#5D2A1A"
  component-quiet: "#8A5A48"
  component-mark: "#B5603C"
  client-fill: "#F0ECFB"
  client-border: "#DAD1F3"
  client-text: "#40307A"
  client-quiet: "#6A5C99"
  client-mark: "#7A5FC4"
  human-fill: "#E6F4E9"
  human-border: "#C5E3CC"
  human-text: "#1C4A2C"
  human-quiet: "#48704F"
  human-mark: "#3F8A57"
  status-pass: "#15803D"
  status-attention: "#B45309"
  status-fail: "#B91C1C"
typography:
  hero:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "48px"
    fontWeight: 500
    lineHeight: "48px"
    letterSpacing: "-1.2px"
  section-headline:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "36px"
    fontWeight: 500
    lineHeight: "40px"
    letterSpacing: "-0.9px"
  page-title:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "28px"
    fontWeight: 500
    lineHeight: "36px"
    letterSpacing: "-0.5px"
  section-title:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 500
    lineHeight: "28px"
  metric-value:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "28px"
    fontWeight: 500
    lineHeight: "32px"
    letterSpacing: "-0.5px"
    fontFeature: "'tnum' 1"
  body:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: "24px"
  body-app:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: "20px"
  code:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace"
rounded:
  control: "8px"
  card: "12px"
spacing:
  card-gap: "16px"
  card-padding: "20px"
  card-padding-wide: "24px"
  section-app: "48px"
  section-overview: "96px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.panel}"
    rounded: "{rounded.control}"
  button-secondary:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
  button-secondary-hover:
    backgroundColor: "{colors.surface}"
  metric-card-workflow:
    backgroundColor: "{colors.workflow-fill}"
    textColor: "{colors.workflow-text}"
    rounded: "{rounded.card}"
    padding: "{spacing.card-padding}"
  metric-card-component:
    backgroundColor: "{colors.component-fill}"
    textColor: "{colors.component-text}"
    rounded: "{rounded.card}"
    padding: "{spacing.card-padding}"
  metric-card-client:
    backgroundColor: "{colors.client-fill}"
    textColor: "{colors.client-text}"
    rounded: "{rounded.card}"
    padding: "{spacing.card-padding}"
  record-card:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.card}"
    padding: "{spacing.card-padding}"
  sidebar-item-current:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
---

# Design System: Workflow Factory

<!-- Target design, agreed before implementation. The app's code does not match it yet. Do not take colors, type or components from the old UI. Once the restyle is built, re-run /impeccable document to record what shipped. -->

## Overview

Workflow Factory looks like a well-made report: near-white pages, black text, thin borders and lots of space. Color is rare and always means something. The design works first for a hiring manager who is skimming, so headings are clear, key numbers come first and decoration is minimal.

[Evidence](https://evidence.dev/) is the main reference. When this file doesn't cover something, follow Evidence's look, but not its sales-page layout. The tinted metric cards come from [Steep](https://steep.app/), without its serif headlines, line illustrations or large soft corners. Full-width visuals come from [Wattenberger 2019](https://2019.wattenberger.com/).

This is a replacement for the app's earlier indigo style, not an adjustment of it. The app's pages, tabs and functions stay; its old look carries no weight.

**Key characteristics:**
- Near-white pages with white panels and 1px borders
- One sans family at medium weight, with large headlines on the main page
- Three pale tints, one each for workflows, components and clients
- Ink, not a brand color, for buttons, links and focus rings
- Flat, still pages; light only

## Colors

A neutral base, with three tints that identify types.

### Neutral

- **Ground:** page background.
- **Panel:** cards, tables and panels.
- **Surface:** hover, the selected menu item and code.
- **Border:** all thin borders on white or near-white.
- **Ink:** text, main buttons, links, the current tab and focus rings. Links in running text are underlined.
- **Quiet:** secondary text.

### Types

Each type has a fill, border, text, quiet text and chart mark color.

- **Workflows:** blue.
- **Components:** peach.
- **Clients:** violet.

Use tints on metric cards, type tags, type icons and the first series in a chart. Do not tint page backgrounds, the sidebar, tables, docs or buttons. The mark colors are for chart shapes and icons, not text.

### Review scope

The review scope graphic in Development process colors by who does the work, not by type. The colors are the same in its Workflow, Component and Client frames.

- **Human scope:** light green, used only here. **AI scope:** the workflow blue. In this graphic, blue means AI, not workflows, and green does not mean pass.
- Always with the label and icon, so color never carries the meaning alone.

### Status

- **Pass**, **needs attention** and **fail** are for text and small icons, never card fills.
- Always include a word, such as "missed".
- On a tinted card, color only the status icon and set the word in that type's text color. The pass and attention colors fall just below 4.5:1 on the tints.

### Named Rules

**The One Type Rule.** A page about one type uses only that type's tint. The tints appear together only where types are listed together, such as the main page. The review scope graphic is the exception (see Review scope).

**The Never Color Alone Rule.** Every tint or status color comes with a name, word or icon that says the same thing.

## Typography

**Font:** Inter for headings and text, self-hosted by the app. **Code:** the system monospace font, for code, paths and commit facts only.

### Hierarchy

- **Hero:** the main page's main headline.
- **Section headline:** section headings on the main page.
- **Page title:** the title of each working page in the app.
- **Section title:** headings within a working page.
- **Metric value:** the large number on a metric card, in tabular figures.
- **Body:** running text on the main page.
- **Body app:** text, tables and controls on working pages.

### Named Rules

**The Medium Weight Rule.** Headlines are weight 500, never bolder. Size and space create the hierarchy.

**The Ink Headline Rule.** Headlines of every size are ink only.

## Layout

- **App structure:** one scrolling main page, plus a page for each workflow, component and client.
- **Sidebar:** links to the main page's sections: Overview, then Library with Workflows, Workflow components and Workflow clients indented under it. Library is only a menu group: it opens Workflows and is never highlighted. Narrow screens use a top bar without Library, whose links scroll sideways when they don't fit.
- **Lists:** record cards in a grid, as sections of the main page.
- **Detail pages:** the name, its description, then a secondary "View on GitHub" button with the GitHub icon, which opens the record's folder on the public repo's `main` branch in a new tab. Then the tabs, whose results are in plain white tables, not metric cards.
- **Spacing:** 16px between cards, 20 to 24px inside them, 48px between sections on working pages, and at least 96px between sections on the main page.

**Main page.** The app's landing page, top to bottom:
1. Overview: the name as the headline, with a description of one or two short sentences. The tone is plain and matter-of-fact, not a sales pitch.
2. The overview graphic: an animated factory (see Overview graphic), at 70% of the content column's width, and never under 576px on desktop. The island's left corner, not the canvas, sits on the indent (see below). Below 1024px it is full width.
3. Development process, then How it works, both from the root README. Each has a section title and a short intro. Development process is then the review scope graphic: a frame each for Workflow, Component and Client, holding a green Human scope box (solid dots) and a blue AI scope box (hollow dots), always labelled. It is 80% of the content column's width; on phones it is full width. The two scopes sit side by side in a frame, and stack where the frame is under 384px. How it works is plain text in a 560px column, written as instructions, never in the first person: three numbered steps down a thin vertical line, each a title, one sentence, then three short bullets underneath. No cards or columns. **Indent:** headings and intros start at the column's left edge. The overview graphic, review scope graphic and steps share one left edge, 40px in from it. Below 1024px the overview graphic is full width, and the other two are 32px in on tablets and not indented on phones.
4. Workflows, Workflow components and Workflow clients, each a grid of record cards.

## Elevation & Depth

Flat. Borders and small changes in background separate things. Cards have no shadow. Only things that float, such as menus and tooltips, have a light shadow.

**Motion:** on the main page, the review scope graphic and the How it works steps arrive one by one as the reader scrolls. Each moves 20px or less and fades in, tied to scroll position. The graphic builds up while it is in the middle of the window: the Workflow frame, its human scope box, that box's items one by one, then its AI scope; next the arrows draw upward; then Component and Client fill in the same way. It is complete before it reaches the top of the window. On phones, each stacked frame builds as it comes into view. A thin line beside the steps fills with ink; as it reaches a step, the step's dot fills, its title and sentence settle, then its bullets arrive one by one. Apart from the overview graphic, nothing else on the main page moves. The steps use only ink and neutrals, and the graphic adds only its green and blue. Animate only opacity and transform: no pinned scenes, scroll-jacking or bounce, and never a layout shift. Working pages stay still apart from hover and loading states. Hover changes a border or background color; nothing lifts or grows. Everything shows in its finished state with reduced motion, in print and in browsers without scroll-driven CSS.

## Shapes

- **Corners:** 12px on cards and panels, 8px on inputs, buttons and menu items.
- **Borders:** 1px. Grey on white panels, and the type's border color on tinted cards.

## Components

- **Metric card:** tinted fill and border. A label at the top, a large value, then one line of detail in the type's quiet color.
- **Record card:** one workflow, component or client. White with a grey border, a small tinted icon, a name and a short description. The border darkens on hover.
- **Table:** no outer box or stripes. Quiet header text, thin lines between rows, and numbers right-aligned in tabular figures.
- **Tabs:** plain text, with an ink underline on the current tab. Detail pages use this order: README (the default, in capitals), Graph, Evals, Cost metrics, Integration tests, Unit tests. A tab that doesn't apply is left out, not shown empty or disabled.
- **Evals tab:** "What the evals test", with one general sentence and up to two from the README, and a large ink "Run evals" button at the right. Then a plain table, the same for every workflow and component: metric, what it measures, target, result. Metric names are in words, and results are the largest text in the row (20px), left-aligned, with "Met target", "Missed target" or "No target yet" underneath. When and where the last run happened, its time and its cost are one quiet line below. On phones, each row stacks, with the result at the right and the button full width.
- **Cost metrics tab:** a title and one or two sentences from the README, with a large ink run button at the right and a note under it: what the button runs, and what the last run cost and took. The whole run's cost appears only there and in the question before a run. Then a plain table, one row per thing paid for (questions, pages, workflow runs), with the cost of 1, 10 and 100, and the target for 1. The measured cost of 1 is the largest figure (20px); the other two are labelled as estimates. $0 reads "Free", and a missing target "No target yet". A warning in the attention color says when tests failed or a run had errors. On phones, each row becomes a short list.
- **Integration tests and Unit tests tabs:** a title, with a large ink run button at the right and a short note under it about what the run calls or costs. Then a plain table, one result per row, with the result in large figures (20px) at the right. Tests passed is one result, such as "16 of 19", with "3 failed" or "All passed" and its icon underneath; never separate passed and failed counts. When tests failed, a link opens that run on GitHub. No run time. Integration tests also explain in a sentence what they are, show the cost of running them, and list what they check, from the README.
- **Buttons:** the main action is ink with white text. Others are white with a thin border. One main button per view.
- **Sidebar item:** the current item has a surface background and ink text, with no color.
- **Charts:** the page's type mark color first, then ink, then grey. Light gridlines, and direct labels instead of a legend where they fit.
- **Workflow graph:** in its own tab, on a white card. White nodes with thin grey borders. The start and end nodes use the workflow blue.
- **Focus:** every interactive element shows a clear ink focus ring.

## Overview graphic

An isometric, cutaway factory on an island, with thin dark outlines, flat fills and a hard shadow. It shows how a workflow gets built: a person adds a ticket, robots add components and clients, tests and evals run, a person approves, and a truck takes it to `main`. It loops, has a pause button, and starts still with reduced motion.

**Color scheme: Greenhouse.** Deep green and cream, with tomato and plum for the parts being built. It is for this graphic only: the rest of the app keeps the colors above, so a type's color here differs from its tint elsewhere, and the shelves are labelled.

| Role | Color |
| --- | --- |
| Outlines and lettering | `#16302B` |
| Workflows (trays) | `#4FB898` |
| Components | `#F5825F` |
| Clients | `#A985DC` |
| Island side and grass | `#2B6E59`, `#CFE3B4` |
| Floor and walls | `#F3E3C3`, `#FFFDF6`, `#F3EEDD` |
| Road | `#47655F` |
| Robots | `#B5DBC6` |
| Scanner, truck bed and hard hats | `#F7CD62` |
| Approved | `#2FAE63` |

Solid shapes also have a lighter top and a darker right side. The full palette is at the top of `apps/web/src/pages/home/factoryScene.ts`: change both together.

## Do's and Don'ts

### Do:

- **Do** put the key numbers near the top of the page.
- **Do** use the same tint for a type everywhere it appears, except in the review scope graphic.
- **Do** show missing or missed results plainly, with a word.
- **Do** keep all text at 4.5:1 contrast or better.

### Don't:

- **Don't** use indigo, or any type tint, for buttons, links or navigation.
- **Don't** use gradients anywhere in the app.
- **Don't** use shadows on cards, or hover effects that lift or grow.
- **Don't** use serif headlines, extra-bold type or decorative illustrations. The overview graphic is the one illustration.
- **Don't** add a dark theme.

## Starting values to check

These are accepted for the first build but should be checked on real pages, then adjusted here:

- The three type hues and the neutral colors
- Status colors
- Page title, section title, metric value and body text sizes
- Corner sizes and spacing
- The main page's layout
