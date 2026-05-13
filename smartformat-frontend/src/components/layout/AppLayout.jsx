import { Sidebar } from './Sidebar'
import { TopBar } from './TopBar'
import { useState, useEffect } from 'react'

export function AppLayout({ children }) {
  const [sidebarWidth, setSidebarWidth] = useState(260)

  // Watch sidebar state via ResizeObserver on the aside element
  useEffect(() => {
    const sidebar = document.querySelector('aside')
    if (!sidebar) return
    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) {
        setSidebarWidth(entry.contentRect.width)
      }
    })
    observer.observe(sidebar)
    return () => observer.disconnect()
  }, [])

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex transition-colors duration-300">
      <Sidebar />
      <div
        className="flex flex-col flex-1 min-w-0 transition-all duration-300"
        style={{ marginLeft: `${sidebarWidth}px` }}
      >
        <TopBar />
        <div className="flex-1 overflow-auto">
          {children}
        </div>
      </div>
    </div>
  )
}
