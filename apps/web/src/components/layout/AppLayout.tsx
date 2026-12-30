// App shell: a fixed sidebar with the name and the three tabs (a top bar on narrow screens), then the page.

import type { RemixiconComponentType } from "@remixicon/react"
import { Link, NavLink, Outlet } from "react-router"

import { kindIcons } from "@/components/ui"
import { cx, focusRing } from "@/lib/utils"

const navigation: { name: string; to: string; icon: RemixiconComponentType }[] = [
  { name: "Workflows", to: "/workflows", icon: kindIcons.workflow },
  { name: "Components", to: "/components", icon: kindIcons.component },
  { name: "Clients", to: "/clients", icon: kindIcons.client },
]

function NavItems({ className }: { className?: string }) {
  return (
    <ul role="list" className={className}>
      {navigation.map((item) => (
        <li key={item.to}>
          <NavLink
            to={item.to}
            className={({ isActive }) =>
              cx(
                "flex items-center gap-x-2 rounded-control px-2 py-1.5 text-detail font-medium whitespace-nowrap no-underline transition-colors lg:gap-x-2.5 lg:px-2.5 lg:py-2",
                isActive ? "bg-surface text-ink" : "text-quiet hover:bg-surface hover:text-ink",
                focusRing,
              )
            }
          >
            <item.icon className="size-4 shrink-0" aria-hidden />
            {item.name}
          </NavLink>
        </li>
      ))}
    </ul>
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
  return (
    <div className="min-h-screen">
      {/* Sidebar (lg and up) */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:z-40 lg:flex lg:w-60 lg:flex-col lg:gap-y-8 lg:border-r lg:border-rule lg:bg-ground lg:px-4 lg:py-6">
        <div className="px-2.5">
          <Logo />
        </div>
        <nav aria-label="Main">
          <NavItems className="space-y-0.5" />
        </nav>
      </aside>

      {/* Top bar (below lg) */}
      <header className="sticky top-0 z-40 flex flex-col gap-2 border-b border-rule bg-ground px-4 py-2.5 sm:flex-row sm:items-center sm:justify-between sm:px-8 lg:hidden">
        <Logo />
        <nav aria-label="Main">
          <NavItems className="-mx-2 flex gap-1 sm:mx-0" />
        </nav>
      </header>

      <main className="px-4 pt-8 pb-16 sm:px-8 lg:pt-10 lg:pr-10 lg:pl-[calc(15rem+2.5rem)]">
        <Outlet />
      </main>
    </div>
  )
}
