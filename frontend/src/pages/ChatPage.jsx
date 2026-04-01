import { useState, useRef, useEffect } from 'react'
import { api } from '../utils/api'
import { Send, Loader2, Bot, User, Sparkles } from 'lucide-react'

const AGENT_INFO = {
  planner: { name: '规划师', color: 'text-brand-400', bg: 'bg-brand-500/10' },
  coach:   { name: '教练',   color: 'text-accent-green', bg: 'bg-accent-green/10' },
  mentor:  { name: '心理师', color: 'text-accent-purple', bg: 'bg-accent-purple/10' },
}

export default function ChatPage() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      agent_type: 'coach',
      content: '你好！我是你的 AI 备考伙伴 👋\n\n你可以跟我聊任何备考相关的事情，比如：\n• 帮我制定一个学习计划\n• 今天该学什么？\n• 我感觉压力好大…\n\n我会自动判断你需要哪种帮助，把你交给最合适的 Agent 来回答。',
      suggestions: ['帮我制定学习计划', '今天该学什么？', '我有点累了'],
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async (text) => {
    const msg = text || input.trim()
    if (!msg || loading) return

    setInput('')
    setMessages((prev) => [...prev, { role: 'user', content: msg }])
    setLoading(true)

    try {
      const res = await api.chat(msg)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          agent_type: res.agent_type,
          content: res.reply,
          exp_gained: res.exp_gained,
          suggestions: res.suggestions,
        },
      ])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          agent_type: 'coach',
          content: `抱歉，出了点问题：${err.message}`,
          suggestions: [],
        },
      ])
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  return (
    <div className="max-w-3xl mx-auto h-full flex flex-col">
      {/* 头部 */}
      <div className="flex items-center gap-3 pb-4 border-b border-slate-700">
        <div className="w-10 h-10 bg-brand-500/20 rounded-xl flex items-center justify-center">
          <Bot size={22} className="text-brand-400" />
        </div>
        <div>
          <h1 className="font-semibold text-white">AI 备考助手</h1>
          <p className="text-xs text-slate-500">规划师 · 教练 · 心理师 随时为你服务</p>
        </div>
      </div>

      {/* 消息列表 */}
      <div className="flex-1 overflow-y-auto py-6 space-y-6">
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : ''} animate-fade-in-up`}>
            {/* 头像 */}
            {msg.role === 'user' ? (
              <div className="w-8 h-8 bg-slate-700 rounded-lg flex items-center justify-center flex-shrink-0">
                <User size={16} className="text-slate-300" />
              </div>
            ) : (
              <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${AGENT_INFO[msg.agent_type]?.bg || 'bg-brand-500/10'}`}>
                <Bot size={16} className={AGENT_INFO[msg.agent_type]?.color || 'text-brand-400'} />
              </div>
            )}

            {/* 消息体 */}
            <div className={`max-w-[75%] ${msg.role === 'user' ? 'text-right' : ''}`}>
              {/* Agent 标签 */}
              {msg.role === 'assistant' && msg.agent_type && (
                <span className={`text-xs font-medium ${AGENT_INFO[msg.agent_type]?.color || 'text-brand-400'} mb-1 inline-block`}>
                  {AGENT_INFO[msg.agent_type]?.name || 'AI'}
                </span>
              )}

              <div
                className={`px-4 py-3 rounded-2xl whitespace-pre-wrap text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-brand-500 text-white rounded-tr-sm'
                    : 'bg-slate-800 text-slate-200 rounded-tl-sm'
                }`}
              >
                {msg.content}
              </div>

              {/* 经验值 */}
              {msg.exp_gained > 0 && (
                <div className="mt-1 flex items-center gap-1 text-xs text-accent-warm">
                  <Sparkles size={12} />
                  +{msg.exp_gained} EXP
                </div>
              )}

              {/* 快捷建议 */}
              {msg.suggestions?.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {msg.suggestions.map((s, j) => (
                    <button
                      key={j}
                      onClick={() => sendMessage(s)}
                      disabled={loading}
                      className="px-3 py-1.5 text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-full border border-slate-600 transition-colors disabled:opacity-50"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {/* 加载动画 */}
        {loading && (
          <div className="flex gap-3 animate-fade-in-up">
            <div className="w-8 h-8 bg-brand-500/10 rounded-lg flex items-center justify-center">
              <Bot size={16} className="text-brand-400" />
            </div>
            <div className="px-4 py-3 bg-slate-800 rounded-2xl rounded-tl-sm">
              <div className="flex items-center gap-2 text-slate-400 text-sm">
                <Loader2 size={14} className="animate-spin" />
                思考中...
              </div>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* 输入框 */}
      <div className="border-t border-slate-700 pt-4 pb-2">
        <div className="flex items-end gap-3">
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="输入消息... (Enter 发送)"
            rows={1}
            className="flex-1 px-4 py-3 bg-slate-800 border border-slate-600 rounded-xl text-white placeholder-slate-500 resize-none focus:outline-none focus:border-brand-500 transition-colors"
            style={{ maxHeight: '120px' }}
          />
          <button
            onClick={() => sendMessage()}
            disabled={!input.trim() || loading}
            className="px-4 py-3 bg-brand-500 hover:bg-brand-600 text-white rounded-xl transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <Send size={18} />
          </button>
        </div>
      </div>
    </div>
  )
}
