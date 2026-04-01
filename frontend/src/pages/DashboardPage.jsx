import { useEffect, useState } from 'react'
import { useDashboardStore } from '../stores/authStore'
import { api } from '../utils/api'
import {
  CheckCircle2, Circle, Trophy, Flame, Target, Clock,
  TrendingUp, Loader2, Sparkles, Calendar
} from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

export default function DashboardPage() {
  const { dashboard, loading, error, fetchDashboard } = useDashboardStore()
  const [completingId, setCompletingId] = useState(null)

  useEffect(() => {
    fetchDashboard()
  }, [fetchDashboard])

  const handleComplete = async (taskId) => {
    setCompletingId(taskId)
    try {
      await api.completeTask(taskId, { actual_minutes: null })
      fetchDashboard()
    } catch (err) {
      console.error(err)
    } finally {
      setCompletingId(null)
    }
  }

  if (loading && !dashboard) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader2 className="animate-spin text-brand-400" size={32} />
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center py-20">
        <p className="text-red-400 mb-4">{error}</p>
        <button onClick={fetchDashboard} className="text-brand-400 hover:underline">重试</button>
      </div>
    )
  }

  if (!dashboard) return null

  const { user, today_tasks, today_completed, today_total, weekly_study_minutes, knowledge_progress, days_until_exam } = dashboard
  const expPercent = user.exp / (user.level * 100) * 100

  // 图表数据
  const weekDays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
  const today = new Date().getDay()
  const chartData = weekly_study_minutes.map((mins, i) => ({
    day: weekDays[(today - 6 + i + 7) % 7],
    minutes: mins,
    hours: (mins / 60).toFixed(1),
  }))

  return (
    <div className="max-w-6xl mx-auto space-y-6 animate-fade-in-up">
      {/* 顶部状态栏 */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">
            你好，{user.username} 👋
          </h1>
          <p className="text-slate-400 mt-1">
            {days_until_exam != null
              ? `距离${user.target_exam || '考试'}还有 ${days_until_exam} 天`
              : '还没设定考试目标哦'}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 bg-accent-warm/10 text-accent-warm px-4 py-2 rounded-full">
            <Flame size={18} />
            <span className="font-semibold">{user.checkin_streak} 天连签</span>
          </div>
        </div>
      </div>

      {/* 等级 & 经验条 */}
      <div className="bg-slate-900 border border-slate-700 rounded-xl p-6">
        <div className="flex items-center gap-4 mb-3">
          <div className="w-12 h-12 bg-brand-500/20 rounded-xl flex items-center justify-center">
            <Trophy size={24} className="text-brand-400" />
          </div>
          <div className="flex-1">
            <div className="flex items-center justify-between mb-1">
              <span className="font-semibold text-white">
                Lv.{user.level} {user.level_title}
              </span>
              <span className="text-sm text-slate-400">
                {user.exp} / {user.level * 100} EXP
              </span>
            </div>
            <div className="h-3 bg-slate-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-brand-500 to-brand-400 rounded-full animate-exp-grow"
                style={{ width: `${expPercent}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* 统计卡片 */}
      <div className="grid grid-cols-3 gap-4">
        <StatCard
          icon={<Target className="text-brand-400" />}
          label="今日进度"
          value={`${today_completed}/${today_total}`}
          sub="个任务完成"
          color="brand"
        />
        <StatCard
          icon={<Clock className="text-accent-green" />}
          label="本周学习"
          value={`${(weekly_study_minutes.reduce((a, b) => a + b, 0) / 60).toFixed(1)}`}
          sub="小时"
          color="green"
        />
        <StatCard
          icon={<TrendingUp className="text-accent-purple" />}
          label="知识模块"
          value={knowledge_progress.length}
          sub="个进行中"
          color="purple"
        />
      </div>

      <div className="grid grid-cols-5 gap-6">
        {/* 今日任务 */}
        <div className="col-span-3 bg-slate-900 border border-slate-700 rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Calendar size={20} />
              今日任务
            </h2>
            {today_total > 0 && (
              <span className="text-sm text-slate-400">
                {Math.round(today_completed / today_total * 100)}% 完成
              </span>
            )}
          </div>

          {today_tasks.length === 0 ? (
            <div className="text-center py-12 text-slate-500">
              <Sparkles size={32} className="mx-auto mb-3 opacity-50" />
              <p>今天还没有任务</p>
              <p className="text-sm mt-1">去 AI 对话里让规划师帮你安排吧</p>
            </div>
          ) : (
            <div className="space-y-3">
              {today_tasks.map((task) => (
                <div
                  key={task.id}
                  className={`flex items-center gap-4 p-4 rounded-lg border transition-all ${
                    task.completed
                      ? 'bg-accent-green/5 border-accent-green/20'
                      : 'bg-slate-800/50 border-slate-700 hover:border-slate-600'
                  }`}
                >
                  <button
                    onClick={() => !task.completed && handleComplete(task.id)}
                    disabled={task.completed || completingId === task.id}
                    className="flex-shrink-0"
                  >
                    {completingId === task.id ? (
                      <Loader2 size={22} className="animate-spin text-brand-400" />
                    ) : task.completed ? (
                      <CheckCircle2 size={22} className="text-accent-green" />
                    ) : (
                      <Circle size={22} className="text-slate-500 hover:text-brand-400 transition-colors" />
                    )}
                  </button>

                  <div className="flex-1 min-w-0">
                    <p className={`font-medium ${task.completed ? 'text-slate-500 line-through' : 'text-white'}`}>
                      {task.title}
                    </p>
                    <div className="flex items-center gap-3 mt-1 text-sm text-slate-500">
                      <span className="px-2 py-0.5 bg-slate-700 rounded text-xs">{task.module}</span>
                      <span>{task.estimated_minutes} 分钟</span>
                      <span className="text-accent-warm">+{task.exp_reward} EXP</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* 右侧面板 */}
        <div className="col-span-2 space-y-6">
          {/* 学习时长图表 */}
          <div className="bg-slate-900 border border-slate-700 rounded-xl p-6">
            <h3 className="text-sm font-semibold text-slate-400 mb-4">近7天学习时长</h3>
            <ResponsiveContainer width="100%" height={160}>
              <BarChart data={chartData}>
                <XAxis dataKey="day" tick={{ fill: '#64748b', fontSize: 12 }} axisLine={false} tickLine={false} />
                <YAxis hide />
                <Tooltip
                  contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8 }}
                  labelStyle={{ color: '#94a3b8' }}
                  formatter={(v) => [`${v} 分钟`, '学习时长']}
                />
                <Bar dataKey="minutes" fill="#0c87f2" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* 知识掌握度 */}
          <div className="bg-slate-900 border border-slate-700 rounded-xl p-6">
            <h3 className="text-sm font-semibold text-slate-400 mb-4">知识掌握度</h3>
            {knowledge_progress.length === 0 ? (
              <p className="text-slate-500 text-sm">暂无数据</p>
            ) : (
              <div className="space-y-3">
                {knowledge_progress.map((kp) => (
                  <div key={kp.module}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-slate-300">{kp.module}</span>
                      <span className="text-slate-500">{Math.round(kp.mastery_score * 100)}%</span>
                    </div>
                    <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${kp.mastery_score * 100}%`,
                          background: kp.mastery_score > 0.7 ? '#2dd4a8' : kp.mastery_score > 0.4 ? '#ff8c42' : '#f87171',
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

function StatCard({ icon, label, value, sub, color }) {
  return (
    <div className="bg-slate-900 border border-slate-700 rounded-xl p-5">
      <div className="flex items-center gap-3 mb-2">
        <div className={`w-9 h-9 rounded-lg flex items-center justify-center bg-${color === 'brand' ? 'brand-500' : color === 'green' ? 'accent-green' : 'accent-purple'}/10`}>
          {icon}
        </div>
        <span className="text-sm text-slate-400">{label}</span>
      </div>
      <p className="text-2xl font-bold text-white">{value}</p>
      <p className="text-xs text-slate-500 mt-1">{sub}</p>
    </div>
  )
}
