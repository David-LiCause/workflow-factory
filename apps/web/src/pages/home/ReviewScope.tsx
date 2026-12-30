// What people review and what AI builds, for each part of the codebase: the root README's
// docs/images/human-vs-ai-scope.svg as real text. Change both together.

import { RiRobot2Line, RiUserLine } from "@remixicon/react"
import type { CSSProperties } from "react"

import { cx } from "@/lib/utils"

/** An item's place in its sequence, which sets how far into the scroll it arrives (index.css). */
export const order = (i: number) => ({ "--i": i }) as CSSProperties

const readme = { name: "README.md", note: "structured, templatized, <500 words" }
const measured = [{ name: "Cost metrics" }, { name: "Test coverage" }]
const reviewed: { name: string; note?: string }[] = [readme, { name: "Evals" }, ...measured]

export function ReviewScope() {
  return (
    <figure className="mt-10">
      <figcaption className="max-w-[65ch] text-detail text-quiet">
        Every workflow, component and client has a clear boundary. People review the human scope, and
        AI builds and maintains the AI scope.
      </figcaption>
      <div className="mt-5 grid gap-x-4 md:grid-cols-2">
        <Frame title="Workflow" human={reviewed} className="md:col-span-2" />
        <Frame title="Component" human={reviewed} arrow />
        {/* Stacked, only the first arrow shows: a client is not part of a component. */}
        <Frame title="Client" human={[readme, ...measured]} arrow className="max-md:mt-4 max-md:[&>svg]:hidden" />
      </div>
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
      <div className="flex grow flex-col overflow-hidden rounded-card border border-rule bg-panel">
        <h3 className="border-b border-rule px-5 py-2.5 text-name font-medium">{title}</h3>
        <div className="grid grow sm:grid-cols-[3fr_2fr]">
          <div className="px-5 py-4">
            <p className={label}>
              <RiUserLine className="size-4 shrink-0" aria-hidden />
              Human scope
            </p>
            <ul className="mt-2 space-y-1.5">
              {human.map((item, i) => (
                <li key={item.name} className="scroll-scope-item flex gap-2.5" style={order(i)}>
                  <span aria-hidden className="mt-[7px] ml-[5px] size-1.5 shrink-0 rounded-full bg-ink" />
                  <span>
                    {item.name}
                    {item.note && <span className="text-quiet"> ({item.note})</span>}
                  </span>
                </li>
              ))}
            </ul>
          </div>
          <div className="border-rule bg-surface px-5 py-4 text-quiet max-sm:border-t sm:border-l">
            <p className={label}>
              <RiRobot2Line className="size-4 shrink-0" aria-hidden />
              AI scope
            </p>
            <ul className="mt-2">
              <li className="scroll-scope-item flex gap-2.5" style={order(human.length + 1)}>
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
