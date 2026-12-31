// Scrolling for the main page: a link to an anchor goes to that section, and Back returns to where
// you were. The router does neither by itself.

import { useEffect, useLayoutEffect, useRef } from "react"
import { useLocation, useNavigationType } from "react-router"

/** Where each history entry was last scrolled to, by its key. */
const positions = new Map<string, number>()

/** `ready` is false while content that moves the sections is still loading. */
export function useAnchorScroll(ready: boolean) {
  const { key, hash } = useLocation()
  const isBack = useNavigationType() === "POP"
  const mounted = useRef(false)
  const pending = useRef<(() => void) | null>(null) // repeats the scroll once ready
  const isReady = useRef(ready)
  isReady.current = ready

  useLayoutEffect(() => {
    const saved = isBack ? positions.get(key) : undefined
    const section = hash ? document.getElementById(hash.slice(1)) : null
    const scroll = (behavior: ScrollBehavior) => {
      if (saved !== undefined) window.scrollTo({ top: saved, behavior: "instant" })
      else if (section) section.scrollIntoView({ behavior })
      else if (!isBack) window.scrollTo({ top: 0, behavior })
    }
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches
    scroll(mounted.current && !still ? "smooth" : "instant")
    // Like a normal anchor, the next Tab starts from the section.
    if (saved === undefined) section?.focus({ preventScroll: true })
    pending.current = isReady.current ? null : () => scroll("instant")

    const save = () => {
      // A position on a half-loaded page isn't where the reader chose to be.
      if (!pending.current) positions.set(key, window.scrollY)
    }
    window.addEventListener("scroll", save, { passive: true })
    return () => window.removeEventListener("scroll", save)
  }, [key, hash, isBack])

  useLayoutEffect(() => {
    if (!ready) return
    pending.current?.()
    pending.current = null
  }, [ready])

  useEffect(() => {
    if (!ready) return
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [ready])

  // Someone who scrolls while the page loads stays where they went.
  useEffect(() => {
    const cancel = () => {
      pending.current = null
    }
    const events = ["wheel", "touchmove", "keydown"] as const
    events.forEach((e) => window.addEventListener(e, cancel, { passive: true }))
    return () => events.forEach((e) => window.removeEventListener(e, cancel))
  }, [])
}
