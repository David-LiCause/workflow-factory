// One list on the main page: a heading, its count, a line about it, then the cards.

import type { ReactNode } from "react"

import { cx } from "@/lib/utils"

/** For anything the sidebar jumps to: stops below the top bar, and shows no outline when focus moves there. */
export const anchor = "scroll-mt-28 outline-none sm:scroll-mt-20 lg:scroll-mt-10"

export function IndexSection({
  id,
  title,
  count,
  description,
  className,
  children,
}: {
  id: string
  title: string
  count?: string
  description: string
  className?: string
  children: ReactNode
}) {
  return (
    <section id={id} tabIndex={-1} aria-labelledby={`${id}-title`} className={cx(anchor, className)}>
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-1">
        <h3 id={`${id}-title`} className="text-title font-medium">{title}</h3>
        {count && <p className="text-detail text-quiet sm:pb-1">{count}</p>}
      </div>
      <p className="mt-3 max-w-[65ch] text-detail text-quiet">{description}</p>
      {children}
    </section>
  )
}
