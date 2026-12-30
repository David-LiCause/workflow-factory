// What people review and what AI builds, for each part of the codebase: the root README's
// docs/images/human-vs-ai-scope.svg as real text. Change both together.

import { RiRobot2Line, RiUserLine } from "@remixicon/react"
import type { CSSProperties } from "react"

import { cx } from "@/lib/utils"

/** An item's place in its sequence, which sets how far into the scroll it arrives (index.css). */
const order = (i: number) => ({ "--i": i }) as CSSProperties

const readme = { name: "README.md", note: "structured, templatized, <500 words" }
const coverage = { name: "Test coverage" }
const reviewed = [readme, { name: "Evals" }, { name: "Cost metrics" }, coverage]

/** 80% of the page column, centred in it like the overview graphic. */
export function ReviewScope() {
  return (
    <figure
      aria-label="The human scope and AI scope of each workflow, component and client"
      className="mx-2 mt-8 grid gap-x-4 sm:mx-auto sm:w-4/5 sm:min-w-[32.5rem] sm:grid-cols-2"
    >
      <Frame title="Workflow" human={reviewed} className="sm:col-span-2" />
      <Frame title="Component" human={reviewed} arrow />
      {/* Stacked, only the first arrow shows: a client is not part of a component. */}
      <Frame title="Client" human={[readme, coverage]} arrow className="max-sm:mt-4 max-sm:[&>svg]:hidden" />
    </figure>
  )
}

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
    <div className={cx("scroll-scope flex flex-col text-detail", className)}>
      {arrow && (
        <svg aria-hidden viewBox="0 0 12 36" className="mx-auto my-1 h-9 w-3 shrink-0 text-quiet" fill="none" stroke="currentColor">
          <path d="M6 36V2M2 6l4-4 4 4" />
        </svg>
      )}
      <div className="@container flex grow flex-col overflow-hidden rounded-card border border-rule bg-panel">
        <h3 className="border-b border-rule px-5 py-2.5 text-name font-medium">{title}</h3>
        {/* The scopes sit side by side in a frame of 24rem or more, and stack in a narrower one. */}
        <div className="grid grow grid-rows-[1fr_auto] gap-2 p-2 @sm:grid-cols-[3fr_2fr] @sm:grid-rows-1">
          <div className="rounded-control border border-human-rule bg-human-fill px-3.5 py-3 text-human-text">
            <p className={label}>
              <RiUserLine className="size-4 shrink-0 text-human-mark" aria-hidden />
              Human scope
            </p>
            <ul className="mt-2 space-y-1.5">
              {human.map((item, i) => (
                <li key={item.name} className="scroll-scope-item flex gap-2.5" style={order(i)}>
                  <span aria-hidden className="mt-[7px] ml-[5px] size-1.5 shrink-0 rounded-full bg-human-mark" />
                  <span>
                    {item.name}
                    {item.note && <span className="text-human-quiet"> ({item.note})</span>}
                  </span>
                </li>
              ))}
            </ul>
          </div>
          <div className="rounded-control border border-ai-rule bg-ai-fill px-3.5 py-3 text-ai-text">
            <p className={label}>
              <RiRobot2Line className="size-4 shrink-0 text-ai-mark" aria-hidden />
              AI scope
            </p>
            <ul className="mt-2">
              <li className="scroll-scope-item flex gap-2.5" style={order(human.length + 1)}>
                <span aria-hidden className="mt-[7px] ml-[5px] size-1.5 shrink-0 rounded-full border border-ai-mark" />
                Code
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
