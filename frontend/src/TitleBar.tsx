import { useEffect, useState } from 'react'
import './TitleBar.css'

declare global {
  interface Window {
    pywebview?: {
      api: {
        drag_window: (startX: number, startY: number, windowX: number, windowY: number) => Promise<boolean>
        minimize_window: () => Promise<void>
        maximize_window: () => Promise<void>
        close_window: () => Promise<void>
        is_maximized: () => Promise<boolean>
      }
    }
  }
}

function TitleBar() {
  const [isMaximized, setIsMaximized] = useState(false)

  useEffect(() => {
    // Setup event listeners after component mounts
    const dragArea = document.querySelector('.title-bar-drag-area') as HTMLElement | null
    const minBtn = document.querySelector('.minimize-btn') as HTMLElement | null
    const maxBtn = document.querySelector('.maximize-btn') as HTMLElement | null
    const closeBtn = document.querySelector('.close-btn') as HTMLElement | null

    const handleDrag = (e: Event) => {
      const mouseEvent = e as MouseEvent
      if (mouseEvent.button === 0 && window.pywebview?.api) {
        mouseEvent.preventDefault()
        // If maximized, restore first then drag will work normally
        if (isMaximized) {
          window.pywebview.api.maximize_window()
          // Small delay to let restore complete, then start drag
          setTimeout(() => {
            if (window.pywebview?.api) {
              window.pywebview.api.drag_window(
                mouseEvent.screenX,
                mouseEvent.screenY,
                window.screenX,
                window.screenY
              )
            }
          }, 50)
        } else {
          window.pywebview.api.drag_window(
            mouseEvent.screenX,
            mouseEvent.screenY,
            window.screenX,
            window.screenY
          )
        }
      }
    }

    const handleMinimize = () => {
      window.pywebview?.api?.minimize_window()
    }

    const handleMaximize = () => {
      console.log('Maximize button clicked')
      if (window.pywebview?.api) {
        console.log('API available, calling maximize_window')
        window.pywebview.api.maximize_window()
        // Toggle local state after a short delay
        setTimeout(() => {
          setIsMaximized(prev => !prev)
        }, 50)
      } else {
        console.log('API not available')
      }
    }

    const handleClose = () => {
      window.pywebview?.api?.close_window()
    }

    dragArea?.addEventListener('mousedown', handleDrag)
    minBtn?.addEventListener('click', handleMinimize)
    maxBtn?.addEventListener('click', handleMaximize)
    closeBtn?.addEventListener('click', handleClose)

    // Poll maximized state periodically
    const stateInterval = setInterval(async () => {
      if (window.pywebview?.api?.is_maximized) {
        const state = await window.pywebview.api.is_maximized()
        setIsMaximized(state)
      }
    }, 500)

    return () => {
      dragArea?.removeEventListener('mousedown', handleDrag)
      minBtn?.removeEventListener('click', handleMinimize)
      maxBtn?.removeEventListener('click', handleMaximize)
      closeBtn?.removeEventListener('click', handleClose)
      clearInterval(stateInterval)
    }
  }, [isMaximized])

  return (
    <div className="title-bar">
      <div className="title-bar-drag-area">
        <span className="title-bar-text">desktop-app</span>
      </div>
      <div className="title-bar-controls">
        <button className="control-btn minimize-btn" data-no-drag aria-label="Minimize">
          <svg width="10" height="10" viewBox="0 0 10 10">
            <line x1="1" y1="5" x2="9" y2="5" stroke="currentColor" strokeWidth="1.5" />
          </svg>
        </button>
        <button className="control-btn maximize-btn" data-no-drag aria-label={isMaximized ? "Restore" : "Maximize"}>
          {isMaximized ? (
            // Restore icon (two overlapping rectangles)
            <svg width="10" height="10" viewBox="0 0 10 10">
              <rect x="2.5" y="0.5" width="7" height="7" fill="none" stroke="currentColor" strokeWidth="1.5" />
              <rect x="0.5" y="2.5" width="7" height="7" fill="none" stroke="currentColor" strokeWidth="1.5" />
            </svg>
          ) : (
            // Maximize icon (single rectangle)
            <svg width="10" height="10" viewBox="0 0 10 10">
              <rect x="1.5" y="1.5" width="7" height="7" fill="none" stroke="currentColor" strokeWidth="1.5" />
            </svg>
          )}
        </button>
        <button className="control-btn close-btn" data-no-drag aria-label="Close">
          <svg width="10" height="10" viewBox="0 0 10 10">
            <line x1="1.5" y1="1.5" x2="8.5" y2="8.5" stroke="currentColor" strokeWidth="1.5" />
            <line x1="8.5" y1="1.5" x2="1.5" y2="8.5" stroke="currentColor" strokeWidth="1.5" />
          </svg>
        </button>
      </div>
    </div>
  )
}

export default TitleBar


