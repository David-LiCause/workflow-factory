// What people review and what AI builds, for each part of the codebase: the root README's
// docs/images/human-vs-ai-scope.svg as real text. Change both together.

import { RiRobot2Line, RiUserLine } from "@remixicon/react"
import type { CSSProperties } from "react"

import type { Kind } from "@/components/ui"
import { cx } from "@/lib/utils"

/** A part's place in its frame's sequence, which sets how far into the scroll it arrives (index.css). */
const order = (i: number) => ({ "--i": i }) as CSSProperties

const readme = { name: "README.md", note: "structured, templatized, <500 words" }
const coverage = { name: "Test coverage" }
const reviewed = [readme, { name: "Evals" }, { name: "Cost metrics" }, coverage]

/** 80% of the page column, centred in it like the overview graphic. */
export function ReviewScope() {
  return (
    <figure
      aria-label="The human scope and AI scope of each workflow, component and client"
      className="scroll-scope mx-2 mt-8 grid gap-x-4 sm:mx-auto sm:w-4/5 sm:min-w-[32.5rem] sm:grid-cols-2"
    >
      <Frame kind="workflow" title="Workflow" human={reviewed} className="sm:col-span-2" />
      <Frame kind="component" title="Component" human={reviewed} arrow />
      {/* Stacked, only the first arrow shows: a client is not part of a component. */}
      <Frame kind="client" title="Client" human={[readme, coverage]} arrow className="max-sm:mt-4 max-sm:[&>[data-arrow]]:hidden" />
    </figure>
  )
}

/** The human scope is in the type's tint and the AI scope is neutral, so what people review stands out. */
function Frame({
  kind,
  title,
  human,
  arrow = false,
  className,
}: {
  kind: Kind
  title: string
  human: { name: string; note?: string }[]
  arrow?: boolean
  className?: string
}) {
  const label = "flex items-center gap-1.5 font-medium"
  return (
    <div data-kind={kind} className={cx("scroll-scope-frame flex flex-col text-detail", className)}>
      {arrow && (
        <div data-arrow aria-hidden className="mx-auto my-1 h-9 w-3 shrink-0 overflow-hidden">
          <svg viewBox="0 0 12 36" className="scroll-scope-arrow size-full text-quiet" fill="none" stroke="currentColor">
            <path d="M6 36V2M2 6l4-4 4 4" />
          </svg>
        </div>
      )}
      <div className="scroll-scope-part @container flex grow flex-col overflow-hidden rounded-card border border-rule bg-panel">
        <h3 className="border-b border-rule px-5 py-2.5 text-name font-medium">{title}</h3>
        {/* The scopes sit side by side in a frame of 24rem or more, and stack in a narrower one. */}
        <div className="grid grow grid-rows-[1fr_auto] gap-2 p-2 @sm:grid-cols-[3fr_2fr] @sm:grid-rows-1">
          <div className="scroll-scope-part rounded-control border border-kind-rule bg-kind-fill px-3.5 py-3 text-kind-text" style={order(1)}>
            <p className={label}>
              <RiUserLine className="size-4 shrink-0 text-kind-mark" aria-hidden />
              Human scope
            </p>
            <ul className="mt-2 space-y-1.5">
              {human.map((item, i) => (
                <li key={item.name} className="scroll-scope-item flex gap-2.5" style={order(i + 2)}>
                  <span aria-hidden className="mt-[7px] ml-[5px] size-1.5 shrink-0 rounded-full bg-kind-mark" />
                  <span>
                    {item.name}
                    {item.note && <span className="text-kind-quiet"> ({item.note})</span>}
                  </span>
                </li>
              ))}
            </ul>
          </div>
          <div className="scroll-scope-part rounded-control border border-rule bg-surface px-3.5 py-3 text-ink" style={order(human.length + 2)}>
            <p className={label}>
              <RiRobot2Line className="size-4 shrink-0 text-quiet" aria-hidden />
              AI scope
            </p>
            <ul className="mt-2">
              <li className="flex gap-2.5">
                <span aria-hidden className="mt-[7px] ml-[5px] size-1.5 shrink-0 rounded-full border border-quiet" />
                Code
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
