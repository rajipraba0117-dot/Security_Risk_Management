import { useEffect, useState, type FormEvent } from 'react'

type UserRole = 'admin' | 'project_manager' | 'security_analyst'

type User = {
  id: string
  email: string
  full_name: string
  role: UserRole
  is_active: boolean
  created_at: string
}

type LoginResponse = {
  access_token: string
  token_type: 'bearer'
  expires_in: number
  user: User
}

type RiskAnalysisResult = {
  serial_number: string
  project_name: string
  potential_incident: string
  threat_category: string
  likelihood: number
  impact: number
  risk_score: number
  classification: 'low' | 'medium' | 'high' | 'critical'
  rationale: string
  mitigation_recommendations: string[]
  status: string
}

type RiskAnalysisResponse = {
  analyzed_rows: number
  review_required: boolean
  results: RiskAnalysisResult[]
}

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '')
const TOKEN_KEY = 'sentinel_access_token'

const modules = [
  { number: '01', title: 'Projects', detail: 'Manage project scope, owners, and team membership.', icon: '◫' },
  { number: '02', title: 'Tasks', detail: 'Connect delivery work to its security context.', icon: '✓' },
  { number: '03', title: 'Risk register', detail: 'Record, score, classify, and review project risks.', icon: '⌁' },
  { number: '04', title: 'AI analysis', detail: 'Review explainable recommendations from the AI agent.', icon: '✳' },
  { number: '05', title: 'Mitigations', detail: 'Track approved actions, owners, and due dates.', icon: '↗' },
  { number: '06', title: 'Audit & reports', detail: 'Review changes and summarize project exposure.', icon: '▤' },
]

function roleLabel(role: UserRole): string {
  return role.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <span className="grid size-11 place-items-center rounded-2xl bg-cyan-300/10 text-lg font-semibold text-cyan-200 ring-1 ring-cyan-200/20">S</span>
      <span>
        <span className="block text-sm font-bold tracking-[0.16em] text-slate-100">SENTINEL</span>
        {!compact && <span className="mt-0.5 block text-xs text-slate-500">Project security workspace</span>}
      </span>
    </div>
  )
}

function LoginScreen({ onLogin }: { onLogin: (user: User, token: string) => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setIsSubmitting(true)

    try {
      const response = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ email: email.trim(), password }),
      })

      if (!response.ok) {
        if (response.status === 401) {
          throw new Error('Email or password is incorrect. Check your credentials and try again.')
        }
        if (response.status === 503) {
          throw new Error('Sign-in is not configured. Contact your administrator.')
        }
        throw new Error('Unable to sign in right now. Please try again.')
      }

      const result = (await response.json()) as LoginResponse
      onLogin(result.user, result.access_token)
    } catch (caught) {
      if (caught instanceof TypeError) {
        setError('Cannot reach the security API. Make sure the backend is running, then retry.')
      } else {
        setError(caught instanceof Error ? caught.message : 'Unable to sign in. Please try again.')
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="login-shell min-h-screen text-slate-100">
      <div className="login-layout mx-auto grid min-h-screen max-w-[1440px] lg:grid-cols-[1.05fr_0.95fr]">
        <section className="login-story relative hidden overflow-hidden px-12 py-10 lg:flex lg:flex-col lg:justify-between xl:px-16">
          <div className="story-glow pointer-events-none absolute inset-0" />
          <div className="relative z-10"><Brand /></div>

          <div className="relative z-10 max-w-xl py-14">
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-cyan-200/15 bg-cyan-200/[0.06] px-3 py-1.5 text-xs font-medium text-cyan-100">
              <span className="size-1.5 rounded-full bg-cyan-300" /> AI-assisted · Human governed
            </div>
            <h1 className="text-5xl font-semibold leading-[1.08] tracking-tight xl:text-6xl">A clearer view of project security.</h1>
            <p className="mt-6 max-w-lg text-base leading-7 text-slate-400">Identify risk early, understand its impact, and coordinate mitigation with decisions that stay firmly in human hands.</p>
            <div className="mt-12 grid max-w-lg grid-cols-2 gap-3">
              <div className="story-stat"><span className="stat-icon">01</span><span><b>Structured risk</b><small>Consistent 1–5 scoring</small></span></div>
              <div className="story-stat"><span className="stat-icon">02</span><span><b>Human approval</b><small>People own every action</small></span></div>
            </div>
          </div>

          <div className="relative z-10 flex items-center justify-between border-t border-white/[0.08] pt-5 text-xs text-slate-500">
            <span>Security operations, made clear.</span>
            <span>ACADEMIC PROJECT</span>
          </div>
        </section>

        <section className="login-form-panel flex min-h-screen flex-col px-6 py-7 sm:px-10 lg:px-14 xl:px-20">
          <header className="flex items-center justify-between lg:justify-end">
            <div className="lg:hidden"><Brand compact /></div>
            <span className="hidden rounded-full border border-white/10 px-3 py-1.5 text-xs text-slate-400 lg:inline-flex">SECURE WORKSPACE</span>
          </header>

          <div className="my-auto w-full max-w-[410px] self-center py-14">
            <div className="mb-9 lg:hidden">
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-cyan-200">AI-assisted · Human governed</p>
              <h1 className="mt-3 text-3xl font-semibold leading-tight tracking-tight">Your security workspace, in focus.</h1>
            </div>
            <div className="mb-8">
              <p className="text-xs font-semibold uppercase tracking-[0.22em] text-cyan-200">Welcome back</p>
              <h2 className="mt-3 text-3xl font-semibold tracking-tight">Sign in to Sentinel</h2>
              <p className="mt-2 text-sm leading-6 text-slate-400">Use the email address and password provided by your administrator.</p>
            </div>

            <form className="space-y-5" onSubmit={handleSubmit}>
              <div>
                <label className="mb-2 block text-sm font-medium text-slate-200" htmlFor="email">Username (email address)</label>
                <input
                  autoComplete="username"
                  className="login-input"
                  id="email"
                  name="email"
                  type="email"
                  inputMode="email"
                  placeholder="you@organization.com"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                  maxLength={320}
                />
              </div>
              <div>
                <div className="mb-2 flex items-center justify-between">
                  <label className="block text-sm font-medium text-slate-200" htmlFor="password">Password</label>
                  <span className="text-xs text-slate-500">Private to your account</span>
                </div>
                <input
                  autoComplete="current-password"
                  className="login-input"
                  id="password"
                  name="password"
                  type="password"
                  placeholder="Enter your password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                  maxLength={128}
                />
              </div>

              {error && <div className="login-error" role="alert">{error}</div>}

              <button className="login-submit" disabled={isSubmitting} type="submit">
                {isSubmitting ? <><span className="loading-dot" /> Signing in…</> : <>Sign in <span aria-hidden="true">→</span></>}
              </button>
            </form>

            <div className="mt-6 flex items-start gap-3 rounded-xl border border-white/[0.08] bg-white/[0.025] p-4">
              <span className="mt-0.5 text-cyan-200" aria-hidden="true">◇</span>
              <p className="text-xs leading-5 text-slate-400">Accounts are created by an administrator. AI recommendations never approve risks or perform remediation.</p>
            </div>
          </div>

          <footer className="flex items-center justify-between border-t border-white/[0.08] pt-5 text-xs text-slate-500">
            <span>© Sentinel Security Workspace</span>
            <span>Protected sign-in</span>
          </footer>
        </section>
      </div>
    </main>
  )
}

function riskTone(classification: RiskAnalysisResult['classification']): string {
  return `risk-badge risk-${classification}`
}

function RiskWorkbookPanel({ token }: { token: string }) {
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<RiskAnalysisResponse | null>(null)
  const [error, setError] = useState('')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [isDownloading, setIsDownloading] = useState(false)

  async function downloadTemplate() {
    setError('')
    setIsDownloading(true)
    try {
      const response = await fetch(`${API_BASE_URL}/security-risks/excel-template`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('Could not download the spreadsheet template.')
      const objectUrl = URL.createObjectURL(await response.blob())
      const anchor = document.createElement('a')
      anchor.href = objectUrl
      anchor.download = 'security-risk-import-template.xlsx'
      anchor.click()
      URL.revokeObjectURL(objectUrl)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not download the template.')
    } finally {
      setIsDownloading(false)
    }
  }

  async function analyzeWorkbook(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file) return
    setError('')
    setResult(null)
    setIsAnalyzing(true)
    try {
      const formData = new FormData()
      formData.append('file', file)
      const response = await fetch(`${API_BASE_URL}/security-risks/analyze-excel`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      })
      if (!response.ok) {
        const body = await response.json().catch(() => null) as { detail?: string } | null
        throw new Error(body?.detail || 'The workbook could not be analyzed.')
      }
      setResult(await response.json() as RiskAnalysisResponse)
    } catch (caught) {
      if (caught instanceof TypeError) {
        setError('Cannot reach the security API. Make sure the backend is running, then retry.')
      } else {
        setError(caught instanceof Error ? caught.message : 'The workbook could not be analyzed.')
      }
    } finally {
      setIsAnalyzing(false)
    }
  }

  return (
    <section className="risk-upload-panel" aria-labelledby="risk-upload-title">
      <div className="flex flex-wrap items-start justify-between gap-5">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-cyan-200">Security assessment</p>
          <h2 id="risk-upload-title" className="mt-2 text-2xl font-semibold tracking-tight">Analyze risks from Excel</h2>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">Upload a workbook with a serial number, project name, and description for each row. The project can be new or outside the current workspace. The AI suggests potential incidents and ratings; the backend calculates scores.</p>
        </div>
        <button className="template-button" disabled={isDownloading} onClick={downloadTemplate} type="button">
          {isDownloading ? 'Preparing…' : '↓  Download template'}
        </button>
      </div>

      <div className="mt-5 flex items-start gap-2 rounded-xl border border-amber-300/10 bg-amber-300/[0.035] p-3 text-xs leading-5 text-amber-100/80">
        <span aria-hidden="true">!</span>
        <p>Each row is sent to your configured OpenAI provider for analysis and may incur API usage charges. Do not upload confidential, personal, or regulated data unless your organization has approved that transfer.</p>
      </div>

      <form className="risk-upload-form" onSubmit={analyzeWorkbook}>
        <label className="file-drop" htmlFor="risk-workbook">
          <span className="file-icon" aria-hidden="true">↑</span>
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-medium text-slate-200">{file?.name || 'Choose a security risk workbook'}</span>
            <span className="mt-1 block text-xs text-slate-500">.xlsx · up to 2 MB · maximum 10 data rows</span>
          </span>
          <span className="browse-file">Browse</span>
          <input
            accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            className="sr-only"
            id="risk-workbook"
            onChange={(event) => {
              setFile(event.target.files?.[0] || null)
              setResult(null)
              setError('')
            }}
            type="file"
          />
        </label>
        <button className="login-submit analyze-submit" disabled={!file || isAnalyzing} type="submit">
          {isAnalyzing ? <><span className="loading-dot" /> Analyzing workbook…</> : <>Analyze workbook <span aria-hidden="true">→</span></>}
        </button>
      </form>

      {error && <div className="login-error mt-4" role="alert">{error}</div>}

      {result && (
        <div className="mt-7" aria-live="polite">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-lg font-semibold">Analysis preview</h3>
              <p className="mt-1 text-xs text-slate-400">{result.analyzed_rows} rows analyzed · Nothing has been saved or approved</p>
            </div>
            <span className="human-review-badge">Human review required</span>
          </div>

          <div className="risk-results-grid">
            {result.results.map((risk) => (
              <article className="risk-result-card" key={`${risk.serial_number}-${risk.project_name}`}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-mono text-xs text-cyan-200">{risk.serial_number} <span className="text-slate-600">/</span> {risk.project_name}</p>
                    <h4 className="mt-2 text-base font-semibold leading-6 text-slate-100">{risk.potential_incident}</h4>
                    <p className="mt-1 text-xs text-slate-500">{risk.threat_category}</p>
                  </div>
                  <span className={riskTone(risk.classification)}>{risk.classification} · {risk.risk_score}/25</span>
                </div>

                <div className="risk-meter-row" aria-label={`Likelihood ${risk.likelihood} out of 5; impact ${risk.impact} out of 5`}>
                  <span>Likelihood <b>{risk.likelihood}/5</b></span>
                  <span className="risk-multiplication">×</span>
                  <span>Impact <b>{risk.impact}/5</b></span>
                  <span className="risk-formula">Score <b>{risk.likelihood} × {risk.impact} = {risk.risk_score}</b></span>
                </div>

                <div className="risk-explanation">
                  <p><b>Why this rating</b> {risk.rationale}</p>
                </div>

                <div className="mt-4">
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">Suggested mitigations · review before use</p>
                  <ul className="mt-2 space-y-2">
                    {risk.mitigation_recommendations.map((recommendation, index) => (
                      <li className="flex gap-2 text-sm leading-5 text-slate-300" key={`${index}-${recommendation}`}>
                        <span className="text-cyan-300" aria-hidden="true">↗</span><span>{recommendation}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </article>
            ))}
          </div>
        </div>
      )}
    </section>
  )
}

function Dashboard({ user, token, onLogout }: { user: User; token: string; onLogout: () => void }) {
  return (
    <main className="min-h-screen px-5 py-7 text-slate-100 sm:px-8 lg:px-12">
      <div className="mx-auto max-w-7xl">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-6">
          <Brand />
          <div className="flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm font-medium text-slate-200">{user.full_name}</p>
              <p className="mt-0.5 text-xs text-slate-500">{roleLabel(user.role)}</p>
            </div>
            <span className="grid size-10 place-items-center rounded-full border border-cyan-200/20 bg-cyan-200/10 text-sm font-semibold text-cyan-100" aria-hidden="true">
              {user.full_name.trim().charAt(0).toUpperCase()}
            </span>
            <button className="logout-button" onClick={onLogout} type="button">Sign out</button>
          </div>
        </header>

        <section className="grid gap-8 py-12 lg:grid-cols-[1fr_auto] lg:items-end">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-cyan-200">{roleLabel(user.role)} workspace</p>
            <h1 className="mt-3 text-4xl font-semibold tracking-tight sm:text-5xl">Welcome, {user.full_name.split(' ')[0]}.</h1>
            <p className="mt-4 max-w-2xl text-sm leading-6 text-slate-400">Your project security workspace is ready. Choose a module to continue as your access is enabled.</p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-white/[0.03] px-5 py-4 lg:min-w-64">
            <p className="text-xs uppercase tracking-[0.16em] text-slate-500">Signed in as</p>
            <p className="mt-2 text-sm font-medium text-slate-200">{user.email}</p>
            <p className="mt-1 text-xs text-cyan-200">{roleLabel(user.role)}</p>
          </div>
        </section>

        <RiskWorkbookPanel token={token} />

        <section className="pb-12">
          <div className="mb-5 flex items-end justify-between gap-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">Workspace</p>
              <h2 className="mt-2 text-xl font-semibold">Core modules</h2>
            </div>
            <span className="hidden text-xs text-slate-500 sm:block">Modules are being delivered in milestones</span>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {modules.map((module) => (
              <article className="rounded-xl border border-white/10 bg-white/[0.025] p-5 transition hover:border-cyan-200/20 hover:bg-white/[0.04]" key={module.number}>
                <div className="flex items-center justify-between">
                  <h3 className="font-medium">{module.title}</h3>
                  <span className="font-mono text-lg text-cyan-200/70" aria-hidden="true">{module.icon}</span>
                </div>
                <p className="mt-3 text-sm leading-6 text-slate-400">{module.detail}</p>
              </article>
            ))}
          </div>
        </section>
        <footer className="border-t border-white/10 py-5 text-xs text-slate-500">Signed-in access is role-based · AI suggestions require human review</footer>
      </div>
    </main>
  )
}

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(null)
  const [isCheckingSession, setIsCheckingSession] = useState(true)

  useEffect(() => {
    const token = sessionStorage.getItem(TOKEN_KEY)
    if (!token) {
      setIsCheckingSession(false)
      return
    }

    const controller = new AbortController()
    fetch(`${API_BASE_URL}/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) throw new Error('Session expired')
        return response.json() as Promise<User>
      })
      .then((currentUser) => setUser(currentUser))
      .then(() => setToken(token))
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') return
        sessionStorage.removeItem(TOKEN_KEY)
      })
      .finally(() => setIsCheckingSession(false))

    return () => controller.abort()
  }, [])

  function handleLogin(authenticatedUser: User, token: string) {
    sessionStorage.setItem(TOKEN_KEY, token)
    setUser(authenticatedUser)
    setToken(token)
  }

  function handleLogout() {
    sessionStorage.removeItem(TOKEN_KEY)
    setUser(null)
    setToken(null)
  }

  if (isCheckingSession) {
    return <main className="grid min-h-screen place-items-center text-sm text-slate-400">Checking your secure session…</main>
  }

  return user && token ? <Dashboard user={user} token={token} onLogout={handleLogout} /> : <LoginScreen onLogin={handleLogin} />
}
