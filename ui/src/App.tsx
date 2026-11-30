import { useState } from 'react'
import type { FormEvent } from 'react'

type Row = Record<string, string | number | null>

type Exposure = {
  sector: string
  weight: number
  percentage: number
}

type AgentResponse = {
  answer: string
  tool: 'sql_query' | 'exposure_calculator'
  sql?: string
  columns?: string[]
  rows?: Row[]
  row_count?: number
  portfolio_name?: string
  exposures?: Exposure[]
  total_equity_weight?: number
}

const examples = [
  'How many portfolios do we have in total?',
  'What are the sector exposures for the Tech Innovation Fund?',
  'What is the average current price of securities in each sector?',
]

const API_BASE_URL = (import.meta.env.VITE_API_URL ?? '').trim().replace(/\/+$/, '')

const formatLabel = (value: string) =>
  value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())

const formatValue = (value: string | number | null) => {
  if (value === null) return '—'
  if (typeof value === 'number') {
    return Number.isInteger(value)
      ? value.toLocaleString()
      : value.toLocaleString(undefined, { maximumFractionDigits: 3 })
  }
  return value
}

const exposureWidth = (percentage: number) => {
  if (percentage >= 95) return 'w-full'
  if (percentage >= 80) return 'w-5/6'
  if (percentage >= 65) return 'w-2/3'
  if (percentage >= 45) return 'w-1/2'
  if (percentage >= 30) return 'w-1/3'
  if (percentage >= 20) return 'w-1/4'
  if (percentage >= 10) return 'w-1/6'
  return 'w-1/12'
}

function App() {
  const [question, setQuestion] = useState(examples[0])
  const [result, setResult] = useState<AgentResponse | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const ask = async (event: FormEvent) => {
    event.preventDefault()
    if (!question.trim() || loading) return

    setLoading(true)
    setError('')
    try {
      const response = await fetch(`${API_BASE_URL}/api/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: question.trim() }),
      })
      const payload = await response.json()
      if (!response.ok) throw new Error(payload.detail ?? 'Unable to answer that question.')
      setResult(payload)
    } catch (caught) {
      setResult(null)
      setError(caught instanceof Error ? caught.message : 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  const selectExample = (example: string) => {
    setQuestion(example)
    setError('')
  }

  const tableColumns = result?.columns ?? []
  const tableRows = result?.rows ?? []

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 antialiased">
      <div className="mx-auto flex min-h-screen max-w-6xl flex-col px-5 py-8 sm:px-8 lg:px-12">
        <header className="flex items-center justify-between border-b border-white/10 pb-6">
          <div className="flex items-center gap-3">
            <div className="flex size-10 items-center justify-center rounded-xl bg-emerald-400 text-slate-950 shadow-lg shadow-emerald-500/20">
              <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                <path d="M4 17l5-5 4 3 7-8" />
                <path d="M16 7h4v4" />
              </svg>
            </div>
            <div>
              <p className="text-sm font-semibold tracking-wide text-white">Northstar Analytics</p>
              <p className="text-xs text-slate-500">Portfolio intelligence</p>
            </div>
          </div>
          <div className="flex items-center gap-2 rounded-full border border-emerald-400/20 bg-emerald-400/5 px-3 py-1.5 text-xs font-medium text-emerald-300">
            <span className="size-1.5 rounded-full bg-emerald-400" />
            Agent ready
          </div>
        </header>

        <section className="grid flex-1 items-start gap-10 py-12 lg:grid-cols-[0.9fr_1.1fr] lg:py-20">
          <div className="pt-4">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-medium text-slate-400">
              <span className="text-emerald-400">●</span>
              Ask in plain English
            </div>
            <h1 className="max-w-xl text-4xl font-semibold leading-tight tracking-tight text-white sm:text-5xl">
              Your portfolio data,
              <span className="block text-emerald-400">ready to answer.</span>
            </h1>
            <p className="mt-5 max-w-lg text-base leading-7 text-slate-400">
              Query holdings, performance, risk, and equity sector exposure without writing SQL.
              Every answer is calculated directly from the supplied portfolio dataset.
            </p>

            <div className="mt-9 space-y-3">
              <p className="text-xs font-semibold uppercase tracking-widest text-slate-600">Try an example</p>
              {examples.map((example) => (
                <button
                  key={example}
                  type="button"
                  onClick={() => selectExample(example)}
                  className="group flex w-full max-w-lg items-center justify-between gap-4 rounded-xl border border-white/10 bg-white/[0.03] px-4 py-3 text-left text-sm text-slate-400 transition hover:border-emerald-400/30 hover:bg-emerald-400/5 hover:text-slate-200"
                >
                  <span>{example}</span>
                  <span className="text-slate-700 transition group-hover:translate-x-0.5 group-hover:text-emerald-400">→</span>
                </button>
              ))}
            </div>
          </div>

          <div className="overflow-hidden rounded-2xl border border-white/10 bg-slate-900 shadow-2xl shadow-black/30">
            <form onSubmit={ask} className="border-b border-white/10 p-5 sm:p-6">
              <label htmlFor="question" className="mb-3 block text-xs font-semibold uppercase tracking-widest text-slate-500">
                Ask the portfolio agent
              </label>
              <textarea
                id="question"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                rows={3}
                placeholder="e.g. Show the top five holdings by cost basis…"
                className="w-full resize-none rounded-xl border border-white/10 bg-slate-950/70 px-4 py-3 text-sm leading-6 text-white outline-none transition placeholder:text-slate-700 focus:border-emerald-400/50 focus:ring-2 focus:ring-emerald-400/10"
              />
              <div className="mt-3 flex items-center justify-between gap-4">
                <p className="text-xs text-slate-600">Read-only analytics · SQLite</p>
                <button
                  type="submit"
                  disabled={loading || !question.trim()}
                  className="inline-flex items-center gap-2 rounded-lg bg-emerald-400 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-emerald-300 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {loading ? (
                    <span className="size-4 animate-spin rounded-full border-2 border-slate-950/30 border-t-slate-950" />
                  ) : (
                    <svg viewBox="0 0 24 24" className="size-4" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                      <path d="M22 2L11 13" />
                      <path d="M22 2l-7 20-4-9-9-4z" />
                    </svg>
                  )}
                  {loading ? 'Analyzing' : 'Ask agent'}
                </button>
              </div>
            </form>

            <div className="min-h-80 p-5 sm:p-6">
              {!result && !error && !loading && (
                <div className="flex min-h-64 flex-col items-center justify-center text-center">
                  <div className="mb-4 flex size-11 items-center justify-center rounded-full border border-white/10 bg-white/[0.03] text-slate-600">
                    <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                      <path d="M3 3v18h18" />
                      <path d="M7 16l4-5 3 2 5-7" />
                    </svg>
                  </div>
                  <p className="text-sm font-medium text-slate-400">Your answer will appear here</p>
                  <p className="mt-1 text-xs text-slate-600">Choose an example or ask your own question.</p>
                </div>
              )}

              {loading && (
                <div className="space-y-4 py-4" aria-label="Loading answer">
                  <div className="h-4 w-28 animate-pulse rounded bg-white/10" />
                  <div className="h-16 animate-pulse rounded-xl bg-white/5" />
                  <div className="h-28 animate-pulse rounded-xl bg-white/5" />
                </div>
              )}

              {error && (
                <div className="rounded-xl border border-rose-400/20 bg-rose-400/5 p-4 text-sm text-rose-300">
                  <p className="font-semibold">Couldn’t answer that</p>
                  <p className="mt-1 text-rose-300/70">{error}</p>
                </div>
              )}

              {result && !loading && (
                <div>
                  <div className="mb-5 flex items-center justify-between gap-4">
                    <p className="text-xs font-semibold uppercase tracking-widest text-emerald-400">Answer</p>
                    <span className="rounded-full bg-white/5 px-2.5 py-1 text-[11px] text-slate-500">
                      {result.tool === 'sql_query' ? 'SQL query' : 'Exposure calculator'}
                    </span>
                  </div>
                  <p className="text-sm leading-6 text-slate-200">{result.answer}</p>

                  {result.exposures && (
                    <div className="mt-6 space-y-4">
                      {result.exposures.map((item) => (
                        <div key={item.sector}>
                          <div className="mb-1.5 flex justify-between text-xs">
                            <span className="text-slate-400">{item.sector}</span>
                            <span className="font-medium text-slate-200">{item.percentage.toFixed(2)}%</span>
                          </div>
                          <div className="h-2 overflow-hidden rounded-full bg-white/5">
                            <div className={`h-full rounded-full bg-emerald-400 ${exposureWidth(item.percentage)}`} />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {tableColumns.length > 0 && (
                    <div className="mt-6 overflow-x-auto rounded-xl border border-white/10">
                      <table className="w-full min-w-max text-left text-xs">
                        <thead className="bg-white/[0.04] text-slate-500">
                          <tr>
                            {tableColumns.map((column) => (
                              <th key={column} className="px-3 py-2.5 font-medium">{formatLabel(column)}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5">
                          {tableRows.map((row, rowIndex) => (
                            <tr key={rowIndex} className="text-slate-300">
                              {tableColumns.map((column) => (
                                <td key={column} className="px-3 py-2.5">{formatValue(row[column])}</td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {result.sql && (
                    <details className="mt-5 rounded-lg border border-white/5 bg-slate-950/50 px-3 py-2.5">
                      <summary className="cursor-pointer text-xs text-slate-600">View generated SQL</summary>
                      <pre className="mt-3 overflow-x-auto whitespace-pre-wrap text-xs leading-5 text-slate-500">{result.sql}</pre>
                    </details>
                  )}
                </div>
              )}
            </div>
          </div>
        </section>

        <footer className="flex flex-col gap-2 border-t border-white/10 py-5 text-xs text-slate-600 sm:flex-row sm:items-center sm:justify-between">
          <p>Powered by Gemini · Answers grounded in local portfolio data</p>
          <p>13 portfolios · 29 securities · 9 sectors</p>
        </footer>
      </div>
    </main>
  )
}

export default App
