"use client"

import * as React from "react"

/**
 * Put inside a Radix dialog's Content. Radix returns focus to the trigger when
 * a dialog closes, but not when the parent removes an open dialog outright
 * (the `{open && <XDialog open onClose=... />}` pattern used across the
 * portal), which leaves keyboard and screen reader users on <body>
 * (WCAG 2.4.3 Focus Order). The element is captured during render, before the
 * dialog's focus scope moves focus inside, and refocused after unmount only if
 * nothing else has taken focus.
 */
export function ReturnFocus() {
  const [previous] = React.useState(() =>
    typeof document === "undefined" ? null : (document.activeElement as HTMLElement | null)
  )
  React.useEffect(() => {
    return () => {
      requestAnimationFrame(() => {
        const active = document.activeElement
        if (previous?.isConnected && (!active || active === document.body)) previous.focus()
      })
    }
  }, [previous])
  return null
}
