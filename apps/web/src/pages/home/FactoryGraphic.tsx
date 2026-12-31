// The overview's animated graphic: how a workflow gets built, as a small factory. factoryScene.ts
// draws it.

import { RiPauseLine, RiPlayLine } from "@remixicon/react"
import { useEffect, useRef, useState } from "react"

import { Button } from "@/components/tremor/Button"

import { mountFactory } from "./factoryScene"

const reducedMotion = "(prefers-reduced-motion: reduce)"

export function FactoryGraphic() {
  const canvas = useRef<HTMLCanvasElement>(null)
  const factory = useRef<ReturnType<typeof mountFactory> | null>(null)
  // With reduced motion it starts still, and the reader can choose to play it.
  const [playing, setPlaying] = useState(() => !window.matchMedia(reducedMotion).matches)

  useEffect(() => {
    if (!canvas.current) return
    const mounted = mountFactory(canvas.current)
    factory.current = mounted
    return () => mounted.destroy()
  }, [])
  useEffect(() => factory.current?.setPlaying(playing), [playing])
  useEffect(() => {
    const query = window.matchMedia(reducedMotion)
    const follow = () => setPlaying(!query.matches)
    query.addEventListener("change", follow)
    return () => query.removeEventListener("change", follow)
  }, [])

  const Icon = playing ? RiPauseLine : RiPlayLine
  return (
    <figure className="relative mt-8">
      <canvas
        ref={canvas}
        role="img"
        aria-label="A small factory. A person puts a ticket on a tray. Robots add components and clients from the shelves to build a workflow graph. It passes through tests and evals, a person approves it, and a truck takes it to main."
        className="block aspect-[1200/850] w-full"
      />
      <Button
        variant="secondary"
        className="absolute right-0 bottom-0 size-9 p-0 shadow-none"
        aria-label={playing ? "Pause animation" : "Play animation"}
        onClick={() => setPlaying(!playing)}
      >
        <Icon className="size-4" aria-hidden />
      </Button>
    </figure>
  )
}
