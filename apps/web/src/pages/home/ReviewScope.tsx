// What people review and what AI builds, for each part of the codebase: the root README's
// docs/images/human-vs-ai-scope.svg as real text. Change both together.

import { RiRobot2Line, RiUserLine } from "@remixicon/react"
import type { CSSProperties } from "react"

import { cx } from "@/lib/utils"

/** A part's place in its frame's sequence, which sets how far into the scroll it arrives (index.css). */
const order = (i: number) => ({ "--i": i }) as CSSProperties

const readme = { name: "README.md", note: "structured, templatized, <500 words" }
const coverage = { name: "Test coverage metrics" }
const reviewed = [readme, { name: "Eval metrics" }, { name: "Cost metrics" }, coverage]

/** 80% of the page column, indented like the overview graphic and the steps. */
export function ReviewScope() {
  return (
    <figure
      aria-label="The human scope and AI scope of each workflow, component and client"
      className="scroll-scope mt-8 grid gap-x-4 sm:ml-8 sm:w-4/5 lg:ml-10 sm:min-w-[32.5rem] sm:grid-cols-2"
    >
      <Frame title="Workflow" human={reviewed} className="sm:col-span-2" />
      <Frame title="Component" human={reviewed} arrow />
      {/* Stacked, only the first arrow shows: a client is not part of a component. */}
      <Frame title="Client" human={[readme, coverage]} arrow className="max-sm:mt-4 max-sm:[&>[data-arrow]]:hidden" />
    </figure>
  )
}

/** Green is the human scope and blue is the AI scope, in every frame. */
function Frame({
  title,
  human,
  arrow = false,
  className,
}: {
  title: string
  human: { name: string; note?: string }[]
  arrow?: boolean
  className?: string
}) {
  const label = "flex items-center gap-1.5 font-medium"
  return (
    <div className={cx("scroll-scope-frame flex flex-col text-detail", className)}>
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
          <div data-scope="human" className="scroll-scope-part rounded-control border border-kind-rule bg-kind-fill px-3.5 py-3 text-kind-text" style={order(1)}>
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
          <div data-scope="ai" className="scroll-scope-part rounded-control border border-kind-rule bg-kind-fill px-3.5 py-3 text-kind-text" style={order(human.length + 2)}>
            <p className={label}>
              <RiRobot2Line className="size-4 shrink-0 text-kind-mark" aria-hidden />
              AI scope
            </p>
            <ul className="mt-2">
              <li className="flex gap-2.5">
                <span aria-hidden className="mt-[7px] ml-[5px] size-1.5 shrink-0 rounded-full border border-kind-mark" />
                Code
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
