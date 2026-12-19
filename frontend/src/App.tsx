const modules = [
  { number: '01', title: 'Projects', detail: 'Keep project scope, owners, and membership together.' },
  { number: '02', title: 'Tasks', detail: 'Connect delivery work to the security context around it.' },
  { number: '03', title: 'Risk register', detail: 'Record, score, classify, and review project risks.' },
  { number: '04', title: 'AI analysis', detail: 'Generate explainable recommendations for human review.' },
  { number: '05', title: 'Mitigations', detail: 'Track approved actions, owners, and due dates.' },
  { number: '06', title: 'Audit & reports', detail: 'Keep a clear history and summarize project exposure.' },
]

export default function App() {
  return (
    <main className="min-h-screen px-5 py-8 text-slate-100 sm:px-8 lg:px-12">
      <div className="mx-auto max-w-7xl">
        <header className="flex items-center justify-between border-b border-white/10 pb-6">
          <a className="flex items-center gap-3" href="#home" aria-label="Sentinel home">
            <span className="grid size-10 place-items-center rounded-xl bg-cyan-300/10 text-cyan-200 ring-1 ring-cyan-200/20">S</span>
            <span>
              <span className="block text-sm font-semibold tracking-wide">SENTINEL</span>
              <span className="block text-xs text-slate-400">Project security workspace</span>
            </span>
          </a>
          <span className="rounded-full border border-amber-300/20 bg-amber-300/10 px-3 py-1.5 text-xs font-medium text-amber-100">Setup milestone</span>
        </header>

        <section id="home" className="grid gap-12 py-16 lg:grid-cols-[1.1fr_0.9fr] lg:items-center lg:py-24">
          <div>
            <p className="mb-4 text-xs font-semibold uppercase tracking-[0.24em] text-cyan-200">AI-assisted · Human governed</p>
            <h1 className="max-w-3xl text-4xl font-semibold leading-tight tracking-tight sm:text-5xl lg:text-6xl">Make project risk visible. Keep decisions human.</h1>
            <p className="mt-6 max-w-2xl text-base leading-7 text-slate-400">A focused workspace for identifying security risks, understanding their context, and tracking approved mitigations across project teams.</p>
            <div className="mt-8 flex flex-wrap gap-3 text-sm text-slate-300">
              <span className="rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2">Likelihood × impact scoring</span>
              <span className="rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2">Human approval required</span>
            </div>
          </div>

          <aside className="rounded-2xl border border-white/10 bg-slate-900/80 p-6 shadow-2xl shadow-cyan-950/20">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium">Workspace readiness</p>
                <p className="mt-1 text-xs text-slate-400">Foundation is in place for the next milestone</p>
              </div>
              <span className="size-2 rounded-full bg-cyan-300 shadow-[0_0_14px_#67e8f9]" />
            </div>
            <div className="mt-6 space-y-4">
              {['Frontend scaffold', 'API health endpoint', 'PostgreSQL configuration'].map((item, index) => (
                <div className="flex items-center gap-3" key={item}>
                  <span className="grid size-6 place-items-center rounded-full bg-emerald-300/10 text-xs text-emerald-200">✓</span>
                  <span className="flex-1 text-sm text-slate-300">{item}</span>
                  <span className="text-xs text-slate-500">0{index + 1}</span>
                </div>
              ))}
            </div>
            <div className="mt-6 rounded-xl border border-cyan-300/10 bg-cyan-300/[0.04] p-4 text-sm leading-6 text-slate-400">
              AI analysis will provide recommendations only. People remain responsible for approval and action.
            </div>
          </aside>
        </section>

        <section className="pb-16">
          <div className="mb-5 flex items-end justify-between gap-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">Platform map</p>
              <h2 className="mt-2 text-xl font-semibold">Core modules</h2>
            </div>
            <p className="hidden text-xs text-slate-500 sm:block">Modules will be implemented in planned milestones</p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {modules.map((module) => (
              <article className="rounded-xl border border-white/10 bg-white/[0.025] p-5 transition hover:border-cyan-200/20 hover:bg-white/[0.04]" key={module.number}>
                <div className="flex items-center justify-between">
                  <h3 className="font-medium">{module.title}</h3>
                  <span className="font-mono text-xs text-cyan-200/60">{module.number}</span>
                </div>
                <p className="mt-3 text-sm leading-6 text-slate-400">{module.detail}</p>
              </article>
            ))}
          </div>
        </section>
        <footer className="border-t border-white/10 py-5 text-xs text-slate-500">Academic project scaffold · AI suggestions require human review</footer>
      </div>
    </main>
  )
}
