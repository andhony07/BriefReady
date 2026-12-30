import React from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  CheckCircle2,
  AlertTriangle,
  CircleSlash,
  Sparkles,
  FileUp,
  FileText,
  Map,
  ShieldCheck,
  Sun,
  Moon,
  MessageSquareQuote,
} from 'lucide-react';
import { Logo } from './Logo';
import { useTheme } from '../context/ThemeContext';
import { useBrief } from '../context/BriefContext';

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const { runAnalysis } = useBrief();

  const tryExample = async (text: string) => {
    const res = await runAnalysis(text);
    if (res) navigate('/results');
  };

  return (
    <div className="min-h-screen bg-[#F7F8FC] text-[#20243A] dark:bg-[#0B0E1D] dark:text-slate-100 flex flex-col">
      {/* Navbar */}
      <header className="sticky top-0 z-30 border-b border-[#E7E9F1]/80 dark:border-[#1E2542] bg-white/85 dark:bg-[#0B0E1D]/85 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-5 sm:px-8 h-16 flex items-center justify-between">
          <Logo variant="dark" />
          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-[#747B91] dark:text-slate-400">
            <a href="#workflow" className="hover:text-[#20243A] dark:hover:text-white transition-colors">
              Workflow
            </a>
            <a href="#features" className="hover:text-[#20243A] dark:hover:text-white transition-colors">
              Platform
            </a>
            <a href="#classification" className="hover:text-[#20243A] dark:hover:text-white transition-colors">
              Standard
            </a>
          </nav>
          <div className="flex items-center gap-2.5">
            <button
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
              aria-pressed={theme === 'dark'}
              className="p-2 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] text-[#747B91] dark:text-slate-300 hover:text-[#6557F5] transition-colors"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4 text-amber-300" /> : <Moon className="h-4 w-4" />}
            </button>
            <button
              onClick={() => navigate('/dashboard')}
              className="hidden sm:inline-flex items-center px-3.5 py-2 text-sm font-semibold text-[#20243A] dark:text-slate-200 hover:text-[#6557F5] transition-colors"
            >
              Dashboard
            </button>
            <button
              onClick={() => navigate('/analyze')}
              className="inline-flex items-center gap-1.5 rounded-xl gradient-accent px-4 py-2 text-sm font-semibold text-white shadow-glow transition-all hover:opacity-95"
            >
              Analyse Your Brief
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="gradient-hero-bg pt-16 pb-20 sm:pt-22 sm:pb-26 border-b border-[#E7E9F1] dark:border-[#1E2542]">
        <div className="mx-auto max-w-7xl px-5 sm:px-8 grid lg:grid-cols-12 gap-12 items-center">
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35 }}
            className="lg:col-span-6 space-y-6"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-[#6557F5]/25 bg-white/90 dark:bg-[#11162C] px-3.5 py-1.5 text-xs font-semibold text-[#6557F5] dark:text-[#A78BFA] shadow-sm">
              <Sparkles className="h-3.5 w-3.5" />
              BriefReady 2.0 · Intelligent Project Planning Platform
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-[54px] font-extrabold tracking-tight text-[#10152B] dark:text-white leading-[1.08]">
              From Unclear Briefs to Clear{' '}
              <span className="bg-gradient-to-r from-[#6557F5] to-[#A78BFA] bg-clip-text text-transparent">
                Project Blueprints.
              </span>
            </h1>

            <p className="text-base sm:text-lg text-[#747B91] dark:text-slate-300 leading-relaxed max-w-xl">
              Paste a vague client message or upload a PDF, DOCX, or TXT brief. BriefReady extracts
              explicit <strong className="text-[#20243A] dark:text-white">Confirmed</strong> facts,
              flags <strong className="text-[#20243A] dark:text-white">Unclear</strong> wording,
              identifies <strong className="text-[#20243A] dark:text-white">Missing</strong> scope,
              and generates an editable blueprint, roadmap, and exportable report.
            </p>

            <div className="flex flex-wrap items-center gap-3.5 pt-1">
              <button
                onClick={() => navigate('/analyze')}
                className="inline-flex items-center gap-2 rounded-xl gradient-accent px-6 py-3.5 text-sm sm:text-base font-semibold text-white shadow-glow hover:opacity-95 transition-all"
              >
                Analyse Your Brief
                <ArrowRight className="h-4 w-4" />
              </button>
              <button
                onClick={() => navigate('/dashboard')}
                className="inline-flex items-center gap-2 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] bg-white dark:bg-[#11162C] px-6 py-3.5 text-sm sm:text-base font-semibold text-[#20243A] dark:text-white shadow-card hover:border-[#6557F5]/45 transition-all"
              >
                Open Dashboard
              </button>
            </div>

            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 pt-2 text-xs font-medium text-[#747B91] dark:text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4 text-[#48D6AE]" />
                Evidence-first NLP
              </span>
              <span className="inline-flex items-center gap-1.5">
                <FileUp className="h-4 w-4 text-[#6557F5]" />
                PDF · DOCX · TXT Upload
              </span>
              <span className="inline-flex items-center gap-1.5">
                <FileText className="h-4 w-4 text-[#A78BFA]" />
                MD · PDF · DOCX Export
              </span>
            </div>
          </motion.div>

          {/* Blueprint Preview Card */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: 0.08 }}
            className="lg:col-span-6"
          >
            <div className="rounded-2xl border border-[#E7E9F1] dark:border-[#1E2542] bg-white dark:bg-[#11162C] shadow-soft overflow-hidden">
              <div className="flex items-center justify-between px-4 py-3 bg-[#10152B] text-white">
                <div className="flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-400/80" />
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-300/80" />
                  <span className="h-2.5 w-2.5 rounded-full bg-[#48D6AE]" />
                </div>
                <span className="text-[11px] font-medium text-slate-300">
                  BriefReady 2.0 · Blueprint Preview
                </span>
                <span className="text-[11px] font-semibold text-[#48D6AE]">LIVE API</span>
              </div>

              <div className="p-5 space-y-4">
                <div className="rounded-xl bg-[#F7F8FC] dark:bg-[#0D1124] border border-[#E7E9F1] dark:border-[#1E2542] p-3.5">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-[#747B91] dark:text-slate-400 mb-1">
                    Sample Request
                  </p>
                  <p className="text-sm font-medium text-[#20243A] dark:text-slate-100">
                    &ldquo;Build an e-commerce website, but do not include online payment.&rdquo;
                  </p>
                </div>

                <div className="grid grid-cols-3 gap-2.5">
                  <div className="rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200/70 dark:border-emerald-800/50 p-3">
                    <p className="text-[11px] font-semibold text-emerald-700 dark:text-emerald-300">Confirmed</p>
                    <p className="text-2xl font-extrabold text-emerald-900 dark:text-emerald-100">2</p>
                  </div>
                  <div className="rounded-xl bg-violet-50 dark:bg-violet-950/40 border border-violet-200/70 dark:border-violet-800/50 p-3">
                    <p className="text-[11px] font-semibold text-[#6557F5] dark:text-[#A78BFA]">Conflicts</p>
                    <p className="text-2xl font-extrabold text-[#29265F] dark:text-violet-100">1</p>
                  </div>
                  <div className="rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200/70 dark:border-rose-800/50 p-3">
                    <p className="text-[11px] font-semibold text-rose-700 dark:text-rose-300">Missing</p>
                    <p className="text-2xl font-extrabold text-rose-900 dark:text-rose-100">6</p>
                  </div>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="flex items-center gap-2.5 rounded-xl border border-[#E7E9F1] dark:border-[#1E2542] p-2.5">
                    <CheckCircle2 className="h-4 w-4 text-[#48D6AE] shrink-0" />
                    <span>
                      <strong>E-commerce website requested</strong> — exact evidence preserved
                    </span>
                  </div>
                  <div className="flex items-center gap-2.5 rounded-xl border border-[#E7E9F1] dark:border-[#1E2542] p-2.5">
                    <AlertTriangle className="h-4 w-4 text-amber-500 shrink-0" />
                    <span>
                      <strong>Exclusion detected:</strong> Online payment kept out of deliverables
                    </span>
                  </div>
                  <div className="flex items-center gap-2.5 rounded-xl border border-[#E7E9F1] dark:border-[#1E2542] p-2.5">
                    <CircleSlash className="h-4 w-4 text-rose-500 shrink-0" />
                    <span>
                      <strong>Delivery date:</strong> To be confirmed (never invented)
                    </span>
                  </div>
                </div>

                <button
                  onClick={() =>
                    tryExample('Build an e-commerce website, but do not include online payment.')
                  }
                  className="w-full flex items-center justify-center gap-2 rounded-xl bg-[#10152B] dark:bg-[#29265F] text-white py-2.5 text-xs font-semibold hover:bg-[#29265F] dark:hover:bg-[#6557F5] transition-colors"
                >
                  Run this example on the live backend
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Workflow */}
      <section id="workflow" className="mx-auto max-w-7xl px-5 sm:px-8 py-18 sm:py-20">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-2">
            3-Step Workflow
          </p>
          <h2 className="text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
            Turn informal requests into executive-ready plans
          </h2>
        </div>

        <div className="grid md:grid-cols-3 gap-6">
          {[
            {
              step: '01',
              title: 'Paste or upload any brief',
              desc: 'Enter raw client text or drag-and-drop a PDF, DOCX, or TXT document processed safely in memory.',
              icon: FileUp,
            },
            {
              step: '02',
              title: 'Audit facts, gaps & conflicts',
              desc: 'Inspect confidence-scored classifications, negation exclusions, vague terms, and scope-timeline tensions.',
              icon: Sparkles,
            },
            {
              step: '03',
              title: 'Plan, persist & export',
              desc: 'Edit your blueprint, save to SQLite history, review the phased roadmap, and export Markdown, PDF, or DOCX.',
              icon: Map,
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.step} className="br-card p-7">
                <div className="flex items-center justify-between mb-5">
                  <div className="h-11 w-11 rounded-xl bg-[#6557F5]/10 text-[#6557F5] dark:text-[#A78BFA] flex items-center justify-center">
                    <Icon className="h-5 w-5" />
                  </div>
                  <span className="text-2xl font-extrabold text-[#E7E9F1] dark:text-[#1E2542]">
                    {item.step}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-[#10152B] dark:text-white mb-2">{item.title}</h3>
                <p className="text-sm text-[#747B91] dark:text-slate-400 leading-relaxed">{item.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Platform Features */}
      <section
        id="features"
        className="border-y border-[#E7E9F1] dark:border-[#1E2542] bg-white dark:bg-[#0E1226] py-18 sm:py-20"
      >
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {[
              {
                icon: ShieldCheck,
                title: 'Conflict & Negation NLP',
                desc: 'Detects contradictions like "simple app + payments + auth" and preserves explicit exclusions.',
              },
              {
                icon: FileText,
                title: 'Live Markdown Brief Editor',
                desc: 'Edit all 7 brief sections, toggle formatted preview, and persist updates to SQLite.',
              },
              {
                icon: MessageSquareQuote,
                title: 'Prioritised Questions',
                desc: 'Impact-ranked client questions with category filters and one-click clipboard copy.',
              },
              {
                icon: Map,
                title: 'Roadmap & Tech Advisory',
                desc: 'Four-phase delivery blueprint, development tasks, and advisory tech recommendations.',
              },
            ].map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="br-card p-6">
                  <div className="h-10 w-10 rounded-xl bg-[#10152B] dark:bg-[#29265F] flex items-center justify-center mb-4">
                    <Icon className="h-5 w-5 text-[#48D6AE]" />
                  </div>
                  <h3 className="font-bold text-[#10152B] dark:text-white mb-1.5">{f.title}</h3>
                  <p className="text-sm text-[#747B91] dark:text-slate-400 leading-relaxed">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Classification Standard */}
      <section id="classification" className="mx-auto max-w-7xl px-5 sm:px-8 py-16">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 rounded-3xl bg-[#10152B] p-8 sm:p-12 relative overflow-hidden">
          <div className="absolute -right-24 -top-24 h-72 w-72 rounded-full bg-[#6557F5]/25 blur-3xl pointer-events-none" />
          <div className="relative z-10 max-w-xl">
            <h2 className="text-2xl sm:text-3xl font-bold text-white mb-2">
              Start turning vague requests into clear project blueprints.
            </h2>
            <p className="text-slate-300 text-sm">
              Zero paid API keys required. Powered by FastAPI, SQLite, and deterministic evidence-linked NLP.
            </p>
          </div>
          <button
            onClick={() => navigate('/analyze')}
            className="relative z-10 inline-flex items-center gap-2 rounded-xl gradient-accent px-6 py-3.5 text-sm font-semibold text-white shadow-glow hover:opacity-95 shrink-0"
          >
            Launch BriefReady 2.0
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </section>

      <footer className="mt-auto border-t border-[#E7E9F1] dark:border-[#1E2542] bg-white dark:bg-[#0B0E1D] py-7">
        <div className="mx-auto max-w-7xl px-5 sm:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <Logo variant="dark" />
          <p className="text-xs text-[#747B91] dark:text-slate-400">
            BriefReady 2.0 · From Unclear Briefs to Clear Project Blueprints
          </p>
        </div>
      </footer>
    </div>
  );
};
