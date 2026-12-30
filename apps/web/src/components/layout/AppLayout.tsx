// App shell: a fixed sidebar with the name and links to the parts of the main page (a top bar on
// narrow screens), then the page.

import { RiBookOpenLine, RiHome5Line, type RemixiconComponentType } from "@remixicon/react"
import { useLayoutEffect } from "react"
import { Link, Outlet, useLocation, useNavigationType } from "react-router"

import { useCurrentSection } from "@/components/layout/useCurrentSection"
import { kindIcons } from "@/components/ui"
import { cx, focusRing } from "@/lib/utils"

interface NavItem {
  id: string // the section's id on the main page
  name: string
  icon: RemixiconComponentType
}

const overview: NavItem = { id: "overview", name: "Overview", icon: RiHome5Line }
const library: NavItem = { id: "library", name: "Library", icon: RiBookOpenLine }
const libraryItems: NavItem[] = [
  { id: "workflows", name: "Workflows", icon: kindIcons.workflow },
  { id: "components", name: "Components", icon: kindIcons.component },
  { id: "clients", name: "Clients", icon: kindIcons.client },
]
const sectionIds = [overview, library, ...libraryItems].map((item) => item.id)

function NavLink({ item, current }: { item: NavItem; current: boolean }) {
  return (
    <Link
      to={`/#${item.id}`}
      aria-current={current ? "true" : undefined}
      className={cx(
        "flex items-center gap-x-2 rounded-control px-2 py-1.5 text-detail font-medium whitespace-nowrap no-underline transition-colors lg:gap-x-2.5 lg:px-2.5 lg:py-2",
        current ? "bg-surface text-ink" : "text-quiet hover:bg-surface hover:text-ink",
        focusRing,
      )}
    >
      <item.icon className="hidden size-4 shrink-0 md:block" aria-hidden />
      {item.name}
    </Link>
  )
}

function Logo() {
  return (
    <Link to="/" className="text-name font-medium whitespace-nowrap text-ink no-underline">
      workflow-factory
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

  // A record's page opens at its top. The main page does its own scrolling.
  useLayoutEffect(() => {
    if (!isMain && navigationType !== "POP") window.scrollTo({ top: 0, behavior: "instant" })
  }, [pathname, isMain, navigationType])

  return (
    <div className="min-h-screen">
      {/* Sidebar (lg and up) */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:z-40 lg:flex lg:w-60 lg:flex-col lg:gap-y-8 lg:border-r lg:border-rule lg:bg-ground lg:px-4 lg:py-6">
        <div className="px-2.5">
          <Logo />
        </div>
        <nav aria-label="Main">
          <ul role="list" className="space-y-0.5">
            <li>
              <NavLink item={overview} current={current === overview.id} />
            </li>
            <li>
              <NavLink item={library} current={current === library.id} />
              <ul role="list" className="mt-0.5 space-y-0.5 pl-6">
                {libraryItems.map((item) => (
                  <li key={item.id}>
                    <NavLink item={item} current={current === item.id} />
                  </li>
                ))}
              </ul>
            </li>
          </ul>
        </nav>
      </aside>

      {/* Top bar (below lg). There is no room for Library, so its three lists stand alone. */}
      <header className="sticky top-0 z-40 flex flex-col gap-2 border-b border-rule bg-ground px-4 py-2.5 sm:flex-row sm:items-center sm:justify-between sm:px-8 lg:hidden">
        <Logo />
        <nav aria-label="Main">
          <ul role="list" className="-mx-2 flex sm:mx-0 sm:gap-1">
            {[overview, ...libraryItems].map((item) => (
              <li key={item.id}>
                <NavLink
                  item={item}
                  current={current === item.id || (current === library.id && item === libraryItems[0])}
                />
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
