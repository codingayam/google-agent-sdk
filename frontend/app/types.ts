export interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: Date
  error?: boolean
  metadata?: Record<string, any>
}

export interface ChatSession {
  session_id: string
  created_at: Date
  updated_at: Date
  message_count: number
  metadata?: Record<string, any>
}
