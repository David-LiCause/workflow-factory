// The app's building blocks (see DESIGN.md): record cards, the page heading, sections, metric
// cards, tabs, buttons, tags, call-outs and the small text states. Pages compose these and
// use the token roles in index.css, never raw colours.

import {
  RiCheckLine,
  RiCloseLine,
  RiErrorWarningLine,
  RiFlowChart,
  RiPlugLine,
  RiStackLine,
  type RemixiconComponentType,
} from "@remixicon/react"
import { useEffect, useRef, type ComponentPropsWithoutRef, type ReactNode } from "react"
import { Link, type To } from "react-router"

import { Button as TremorButton, type ButtonProps } from "@/components/tremor/Button"
import { cx, focusRing } from "@/lib/utils"

/** What a card, tag or metric is about. Each has its own tint and icon, the same everywhere. */
export type Kind = "workflow" | "component" | "client"

export const kindIcons: Record<Kind, RemixiconComponentType> = {
  workflow: RiFlowChart,
  component: RiStackLine,
  client: RiPlugLine,
}

/** A small, quiet label. */
export function Label({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span className={cx("text-label font-medium text-quiet", className)}>{children}</span>
  )
}

/** A grid of cards, one per record: the index of a tab. */
export function CardGrid({ label, children }: { label: string; children: ReactNode }) {
  return (
    <ul aria-label={label} className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {children}
    </ul>
  )
}

/** One record as a card: its name, a short description, and facts at the foot. The whole card links. */
export function Card({
  kind,
  to,
  name,
  description,
  foot,
}: {
  kind: Kind
  to: To
  name: ReactNode
  description: ReactNode
  foot?: ReactNode
}) {
  const Icon = kindIcons[kind]
  return (
    <li className="flex">
      <Link
        to={to}
        className={cx(
          "flex w-full flex-col gap-2 rounded-card border border-rule bg-panel p-5 text-ink no-underline transition-colors hover:border-rule-strong",
          focusRing,
        )}
      >
        <span className="flex items-center gap-3">
          <span
            data-kind={kind}
            className="flex size-8 shrink-0 items-center justify-center rounded-control border border-kind-rule bg-kind-fill text-kind-mark"
          >
            <Icon className="size-4" aria-hidden />
          </span>
          <span className="min-w-0 text-name font-medium [overflow-wrap:anywhere]">{name}</span>
        </span>
        <span className="line-clamp-4 text-detail text-quiet">{description}</span>
        {foot && (
          <span className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1 pt-3 font-mono text-[13px] text-quiet">
            {foot}
          </span>
        )}
      </Link>
    </li>
  )
}

/** A grey call-out: a note beside the main content. */
export function Callout({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-card border border-rule bg-surface p-4">
      <p className="text-sm font-medium">{title}</p>
      <div className="mt-1 text-sm text-quiet">{children}</div>
    </div>
  )
}

/** Breadcrumbs: Workflows / <record>. */
export function Breadcrumbs({ trail }: { trail: { label: string; to?: To }[] }) {
  return (
    <nav aria-label="Breadcrumb" className="mb-4 text-sm">
      <ol className="flex flex-wrap items-center gap-x-2 gap-y-1">
        {trail.map((crumb, i) => (
          <li key={i} className="flex items-center gap-2">
            {i > 0 && <span className="text-quiet" aria-hidden>/</span>}
            {crumb.to ? (
              <Link to={crumb.to} className="text-quiet no-underline hover:text-ink">
                {crumb.label}
              </Link>
            ) : (
              <span aria-current="page" className="font-medium text-ink">{crumb.label}</span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  )
}

/** The record's large heading, with its count at the right. */
export function PageHead({ title, count, mono = false }: { title: string; count?: ReactNode; mono?: boolean }) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between sm:gap-8">
      <h1
        id="page-title"
        className={cx(
          "text-title font-medium text-balance [overflow-wrap:anywhere]",
          mono && "font-mono",
        )}
      >
        {title}
      </h1>
      {count && <p className="shrink-0 text-sm text-quiet sm:pb-1">{count}</p>}
    </div>
  )
}

/** One line of facts under the heading, in the mono face. */
export function FactLine({ facts }: { facts: ReactNode[] }) {
  return (
    <p className="mt-3 flex flex-wrap gap-x-5 gap-y-1 font-mono text-[13px]/5 text-quiet">
      {facts.map((fact, i) => (
        <span key={i}>{fact}</span>
      ))}
    </p>
  )
}

/** A section: its heading (and an aside at the right), then its content, under a hairline unless `ruled` is off. */
export function Section({
  id,
  title,
  aside,
  ruled = true,
  children,
}: {
  id?: string
  title: string
  aside?: ReactNode
  ruled?: boolean
  children: ReactNode
}) {
  return (
    <section id={id} aria-labelledby={id && `${id}-title`} className="mt-12 scroll-mt-6 first:mt-6">
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-1 pb-3">
        <h2 id={id && `${id}-title`} className="text-section font-medium">
          {title}
        </h2>
        {aside && <div className="text-sm">{aside}</div>}
      </div>
      <div className={cx(ruled && "border-t border-rule")}>{children}</div>
    </section>
  )
}

/** One card of a row: a label, a value, a detail line. */
export interface StripCell {
  key: string
  label: ReactNode
  value: ReactNode
  detail?: ReactNode
  chosen?: boolean
  onClick?: () => void
  to?: To
}

/** A row of small cards. With `kind` they are metric cards in that type's tint. Cards with onClick or
 *  `to` are choices, in white; the chosen one is outlined in ink. */
export function Strip({ cells, label, kind }: { cells: StripCell[]; label?: string; kind?: Kind }) {
  const interactive = cells.some((c) => c.onClick || c.to)
  return (
    <div
      role={interactive ? "group" : undefined}
      aria-label={label}
      data-kind={kind}
      className="grid grid-cols-2 gap-4 sm:grid-cols-[repeat(auto-fit,minmax(10rem,1fr))]"
    >
      {cells.map((cell) => {
        const body = (
          <>
            <span className={cx("text-detail font-medium", kind ? "text-kind-text" : "text-ink")}>{cell.label}</span>
            <span className={cx("mt-1 text-metric font-medium tabular-nums", kind ? "text-kind-text" : "text-ink")}>{cell.value}</span>
            {cell.detail && <span className={cx("text-detail", kind ? "text-kind-quiet" : "text-quiet")}>{cell.detail}</span>}
          </>
        )
        const className = cx(
          "flex min-w-0 flex-col gap-0.5 rounded-card border p-5 text-left [overflow-wrap:anywhere]",
          kind ? "border-kind-rule bg-kind-fill" : cell.chosen ? "border-ink bg-panel" : "border-rule bg-panel",
          !cell.chosen && (cell.onClick || cell.to) && "cursor-pointer transition-colors hover:border-rule-strong",
          focusRing,
        )
        if (cell.to)
          return (
            <Link key={cell.key} to={cell.to} aria-current={cell.chosen ? "page" : undefined} className={cx(className, "no-underline")}>
              {body}
            </Link>
          )
        if (cell.onClick)
          return (
            <button key={cell.key} type="button" aria-pressed={cell.chosen} onClick={cell.onClick} className={className}>
              {body}
            </button>
          )
        return (
          <div key={cell.key} className={className}>
            {body}
          </div>
        )
      })}
    </div>
  )
}

/** For a row of links that scrolls sideways when it doesn't fit: keeps the current one in view. */
export function useCurrentInView(current: string | undefined) {
  const row = useRef<HTMLElement>(null)
  useEffect(() => {
    const link = row.current?.querySelector<HTMLElement>("[aria-current]")
    if (!row.current || !link) return
    const nav = row.current.getBoundingClientRect()
    const box = link.getBoundingClientRect()
    if (box.right > nav.right) row.current.scrollLeft += box.right - nav.right
    else if (box.left < nav.left) row.current.scrollLeft -= nav.left - box.left
  }, [current])
  return row
}

/** Underlined tabs: each is a link, the current one in ink. They scroll sideways when they don't fit. */
export function Tabs({
  label,
  tabs,
  className,
}: {
  label: string
  tabs: { key: string; label: ReactNode; to: To; current: boolean }[]
  className?: string
}) {
  const row = useCurrentInView(tabs.find((t) => t.current)?.key)
  return (
    <nav ref={row} aria-label={label} className={cx("overflow-x-auto border-b border-rule", className)}>
      <ul className="flex gap-3">
        {tabs.map((t) => (
          <li key={t.key}>
            <Link
              to={t.to}
              aria-current={t.current ? "page" : undefined}
              className={cx(
                "inline-flex rounded-t-sm border-b-2 px-1.5 whitespace-nowrap pt-1 pb-2.5 text-detail font-medium no-underline transition-colors",
                t.current ? "border-ink text-ink" : "border-transparent text-quiet hover:border-rule-strong hover:text-ink",
                focusRing,
                "-outline-offset-2", // the row clips what is outside it
              )}
            >
              {t.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  )
}

/** A small tinted tag that names a type. */
export function Tag({ kind }: { kind: Kind }) {
  const Icon = kindIcons[kind]
  return (
    <span
      data-kind={kind}
      className="inline-flex items-center gap-1 rounded-md border border-kind-rule bg-kind-fill px-1.5 text-label font-medium whitespace-nowrap text-kind-text"
    >
      <Icon className="size-3 text-kind-mark" aria-hidden />
      {kind}
    </span>
  )
}

const statuses = {
  pass: { icon: RiCheckLine, color: "text-pass" },
  attention: { icon: RiErrorWarningLine, color: "text-attention" },
  fail: { icon: RiCloseLine, color: "text-fail" },
}

/** A result with its status icon. The words are in the status colour too, except on a tinted card,
 *  where that would be too faint: there, `tinted` leaves them in the card's own text colour. */
export function Status({ status, tinted = false, children }: { status: keyof typeof statuses; tinted?: boolean; children: ReactNode }) {
  const { icon: Icon, color } = statuses[status]
  return (
    <span className={cx("inline-flex items-center gap-1", !tinted && [color, "font-medium"])}>
      <Icon className={cx("shrink-0", tinted ? "size-5" : "size-4", color)} aria-hidden />
      {children}
    </span>
  )
}

/** The main action is ink; `variant="secondary"` is white with a thin border. */
export function Button({ variant = "primary", className, ...props }: Omit<ButtonProps, "variant"> & { variant?: "primary" | "secondary" }) {
  return (
    <TremorButton
      variant={variant}
      className={cx(
        "cursor-pointer shadow-none transition-colors",
        variant === "primary"
          ? "bg-ink text-panel hover:bg-ink/85 disabled:bg-quiet disabled:text-panel"
          : "border-rule bg-panel text-ink hover:border-rule-strong hover:bg-surface disabled:text-gray-400",
        className,
      )}
      {...props}
    />
  )
}

/** An action that reads as a link. */
export function TextButton({ className, ...props }: ComponentPropsWithoutRef<"button">) {
  return (
    <button
      type="button"
      className={cx(
        "cursor-pointer rounded-sm text-detail font-medium text-ink underline decoration-rule-strong hover:decoration-ink disabled:cursor-default disabled:text-quiet disabled:no-underline",
        focusRing,
        className,
      )}
      {...props}
    />
  )
}

/** A grey notice for an unbuilt or empty view. */
export function Notice({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="mt-5 rounded-card border border-rule bg-surface px-5 py-4">
      <p className="text-name font-medium">{title}</p>
      <p className="mt-1 max-w-[60ch] text-detail text-quiet">{children}</p>
    </div>
  )
}

export function Quiet({ children }: { children: ReactNode }) {
  return <p className="py-3 text-detail text-quiet">{children}</p>
}

export function ErrorText({ children }: { children: ReactNode }) {
  return (
    <p role="alert" className="py-3 text-detail text-fail">
      {children}
    </p>
  )
}

export function WarnText({ children }: { children: ReactNode }) {
  return <p className="py-3 text-detail text-attention">{children}</p>
}
