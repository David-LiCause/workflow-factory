import { useEffect, useState } from "react"

/** The id of the section being read: the last one whose top has passed the top of the window. */
export function useCurrentSection(ids: readonly string[], enabled: boolean) {
  const [current, setCurrent] = useState(ids[0])
  useEffect(() => {
    if (!enabled) return
    const update = () => {
      const passed = ids.filter((id) => {
        const section = document.getElementById(id)
        return section && section.getBoundingClientRect().top <= 140
      })
      setCurrent(passed.at(-1) ?? ids[0])
    }
    update()
    // Loading content moves the sections without a scroll event.
    const resized = new ResizeObserver(update)
    resized.observe(document.body)
    window.addEventListener("scroll", update, { passive: true })
    return () => {
      resized.disconnect()
      window.removeEventListener("scroll", update)
    }
  }, [ids, enabled])
  return current
}
