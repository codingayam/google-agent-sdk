'use client'

import { TrashIcon, SparklesIcon } from '@heroicons/react/24/outline'

interface ChatHeaderProps {
  onClearChat: () => void
  sessionId: string | null
}

export default function ChatHeader({ onClearChat, sessionId }: ChatHeaderProps) {
  return (
    <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-4 shadow-sm">
      <div className="max-w-4xl mx-auto flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
            <SparklesIcon className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900 dark:text-white">
              Google Agent Chat
            </h1>
            {sessionId && (
              <p className="text-xs text-gray-500 dark:text-gray-400">
                Session: {sessionId.slice(0, 8)}...
              </p>
            )}
          </div>
        </div>

        <button
          onClick={onClearChat}
          className="flex items-center space-x-2 px-4 py-2 bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 rounded-lg hover:bg-red-100 dark:hover:bg-red-900/30 transition-colors"
          title="Clear chat"
        >
          <TrashIcon className="w-5 h-5" />
          <span className="text-sm font-medium">Clear</span>
        </button>
      </div>
    </header>
  )
}
