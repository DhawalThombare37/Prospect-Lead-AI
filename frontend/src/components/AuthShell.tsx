import React from 'react';
import { Sparkles } from 'lucide-react';

interface Props {
  eyebrow: string;
  heading: string;
  description: string;
  children: React.ReactNode;
}

export function AuthShell({ eyebrow, heading, description, children }: Props) {
  return (
    <main className="grid min-h-screen bg-[#f4f6fb] lg:grid-cols-[1.05fr_0.95fr]">
      <section className="relative hidden overflow-hidden bg-[#101a33] px-12 py-10 text-white lg:flex lg:flex-col lg:justify-between xl:px-20">
        <div className="absolute -right-28 -top-28 h-96 w-96 rounded-full bg-indigo-500/25 blur-3xl" />
        <div className="absolute -bottom-44 -left-20 h-96 w-96 rounded-full bg-cyan-400/20 blur-3xl" />
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_70%_25%,rgba(129,140,248,0.16),transparent_35%)]" />

        <div className="relative flex items-center gap-3">
          <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white/10 ring-1 ring-white/15">
            <Sparkles className="h-5 w-5 text-cyan-200" />
          </span>
          <span className="text-lg font-semibold tracking-tight">LeadGen AI</span>
        </div>

        <div className="relative max-w-xl py-12">
          <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-200">
            Prospect with purpose
          </p>
          <h1 className="mt-5 text-5xl font-semibold leading-[1.08] tracking-tight xl:text-6xl">
            Find the right people.
            <span className="mt-2 block text-indigo-200">Start better conversations.</span>
          </h1>
          <p className="mt-6 max-w-lg text-base leading-7 text-slate-300">
            Turn a clear ideal-customer profile into researched leads, useful context,
            and outreach that sounds like you.
          </p>

          <div className="mt-10 flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.06] p-4 backdrop-blur">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-300/10 text-emerald-200">
              <Sparkles className="h-4 w-4" />
            </span>
            <div>
              <p className="text-sm font-medium text-white">A calmer way to find fit</p>
              <p className="mt-0.5 text-xs text-slate-300">
                Search, review, and manage prospects in one workspace.
              </p>
            </div>
          </div>
        </div>

        <p className="relative text-xs text-slate-400">
          Research that helps you make the first move.
        </p>
      </section>

      <section className="flex min-h-screen flex-col justify-center px-5 py-10 sm:px-10 lg:px-12">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-8 flex items-center gap-2.5 lg:hidden">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-lg shadow-indigo-600/20">
              <Sparkles className="h-5 w-5" />
            </span>
            <span className="text-lg font-semibold tracking-tight text-slate-900">
              LeadGen AI
            </span>
          </div>

          <div className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-[0_24px_70px_-36px_rgba(15,23,42,0.25)] sm:p-9">
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-indigo-600">
              {eyebrow}
            </p>
            <h2 className="mt-3 text-3xl font-semibold tracking-tight text-slate-950">
              {heading}
            </h2>
            <p className="mt-2 text-sm leading-6 text-slate-500">{description}</p>
            <div className="mt-7">{children}</div>
          </div>

          <p className="mt-6 text-center text-xs text-slate-400">
            Your workspace is protected by Neon Managed Auth.
          </p>
        </div>
      </section>
    </main>
  );
}
