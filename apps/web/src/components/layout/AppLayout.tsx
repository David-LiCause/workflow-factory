// App shell: a fixed sidebar with the name and links to the parts of the main page (a top bar on
// narrow screens), then the page.

import { RiBookOpenLine, RiHome5Line, type RemixiconComponentType } from "@remixicon/react"
import { useLayoutEffect } from "react"
import { Link, Outlet, useLocation, useNavigationType } from "react-router"

import { useCurrentSection } from "@/components/layout/useCurrentSection"
import { kindIcons, useCurrentInView } from "@/components/ui"
import { cx, focusRing } from "@/lib/utils"

interface NavItem {
  id: string // the section's id on the main page
  name: string
  icon: RemixiconComponentType
}

const overview: NavItem = { id: "overview", name: "Overview", icon: RiHome5Line }
const lists: NavItem[] = [
  { id: "workflows", name: "Workflows", icon: kindIcons.workflow },
  { id: "components", name: "Workflow components", icon: kindIcons.component },
  { id: "clients", name: "Workflow clients", icon: kindIcons.client },
]
const items = [overview, ...lists]
const sectionIds = items.map((item) => item.id)

function NavLink({ item, current }: { item: NavItem; current: boolean }) {
  return (
    <Link
      to={`/#${item.id}`}
      aria-current={current ? "true" : undefined}
      className={cx(
        "flex items-center gap-x-2 rounded-control px-2 py-1.5 text-detail font-medium whitespace-nowrap no-underline transition-colors lg:gap-x-2.5 lg:px-2.5 lg:py-2",
        current ? "bg-surface text-ink" : "text-quiet hover:bg-surface hover:text-ink",
        focusRing,
        "-outline-offset-2 lg:outline-offset-2", // the top bar clips what is outside it
      )}
    >
      <item.icon className="hidden size-4 shrink-0 lg:block" aria-hidden />
      {item.name}
    </Link>
  )
}

function Logo() {
  return (
    <Link to="/" className="text-name font-medium whitespace-nowrap text-ink no-underline">
      Workflow Factory
    </Link>
  )
}

export function AppLayout() {
  const { pathname } = useLocation()
  const navigationType = useNavigationType()
  const isMain = pathname === "/"
  const section = useCurrentSection(sectionIds, isMain)
  // A record's page belongs to its list: /clients/llm is under Clients.
  const current = isMain ? section : pathname.split("/")[1]

  const topBar = useCurrentInView(current)

  // A record's page opens at its top. The main page does its own scrolling.
  useLayoutEffect(() => {
    if (!isMain && navigationType !== "POP") window.scrollTo({ top: 0, behavior: "instant" })
  }, [pathname, isMain, navigationType])

  return (
    <div className="min-h-screen">
      {/* Sidebar (lg and up) */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:z-40 lg:flex lg:w-60 lg:flex-col lg:gap-y-8 lg:border-r lg:border-rule lg:bg-ground lg:px-3 lg:py-6">
        <div className="px-2.5">
          <Logo />
        </div>
        <nav aria-label="Main">
          <ul role="list" className="space-y-0.5">
            <li>
              <NavLink item={overview} current={current === overview.id} />
            </li>
            <li>
              {/* Library only groups the lists: the page has no such section, so it opens the first. */}
              <NavLink item={{ id: lists[0].id, name: "Library", icon: RiBookOpenLine }} current={false} />
              <ul role="list" className="mt-0.5 space-y-0.5 pl-4">
                {lists.map((item) => (
                  <li key={item.id}>
                    <NavLink item={item} current={current === item.id} />
                  </li>
                ))}
              </ul>
            </li>
          </ul>
        </nav>
      </aside>

      {/* Top bar (below lg), without Library. The links scroll sideways when they don't fit. */}
      <header className="sticky top-0 z-40 flex flex-col gap-2 border-b border-rule bg-ground px-4 py-2.5 sm:flex-row sm:items-center sm:justify-between sm:gap-4 sm:px-8 lg:hidden">
        <Logo />
        <nav ref={topBar} aria-label="Main" className="-mx-4 overflow-x-auto px-2 sm:mx-0 sm:px-0">
          <ul role="list" className="flex w-max">
            {items.map((item) => (
              <li key={item.id}>
                <NavLink item={item} current={current === item.id} />
              </li>
            ))}
          </ul>
        </nav>
      </header>

      <main className="px-4 pt-8 pb-16 sm:px-8 lg:pt-10 lg:pr-10 lg:pl-[calc(15rem+2.5rem)]">
        <Outlet />
      </main>
    </div>
  )
}
