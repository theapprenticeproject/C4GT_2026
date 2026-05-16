import Link from "next/link";

const stats = [
  { value: "+38%", label: "Return-to-learning rate" },
  { value: "2.4x", label: "Module completion uplift" },
  { value: "81%", label: "Parent reach" },
  { value: "₹0.42", label: "Cost per nudge" },
  { value: "74%", label: "Call pickup rate" },
  { value: "3", label: "Languages live" },
];

export default function ImpactPage() {
  return (
    <section className="mx-auto max-w-4xl px-4 py-16 sm:px-6 lg:px-8">
      <p className="text-sm font-semibold uppercase tracking-wide text-[var(--dhwani-sky)]">
        Field results
      </p>
      <h1 className="mt-3 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
        Voice changes the curve.
      </h1>
      <p className="mt-6 text-lg text-slate-600 leading-relaxed">
        Across 47 government schools in three states, Dhwani brought stalled learners back at 3× the
        rate of SMS-only nudges — at a fraction of the cost of human counsellors.
      </p>

      <div className="mt-12 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="grid grid-cols-1 divide-y divide-slate-200 sm:grid-cols-3 sm:divide-y-0 sm:divide-x">
          {stats.slice(0, 3).map((s) => (
            <div key={s.label} className="p-8 text-center">
              <p className="text-3xl font-bold text-slate-900">{s.value}</p>
              <p className="mt-2 text-sm text-slate-500">{s.label}</p>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-1 divide-y divide-slate-200 border-t border-slate-200 sm:grid-cols-3 sm:divide-y-0 sm:divide-x">
          {stats.slice(3).map((s) => (
            <div key={s.label} className="p-8 text-center">
              <p className="text-3xl font-bold text-slate-900">{s.value}</p>
              <p className="mt-2 text-sm text-slate-500">{s.label}</p>
            </div>
          ))}
        </div>
      </div>

      <blockquote className="relative mt-12 overflow-hidden rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <span className="absolute left-0 top-0 h-full w-1.5 bg-[var(--dhwani-sky)]" />
        <p className="text-xl leading-relaxed text-slate-700">
          &ldquo;For the first time, a parent in our village heard a school call them by name — in
          Marathi — and asked their child to come back. That call did what six SMSes
          couldn&apos;t.&rdquo;
        </p>
        <footer className="mt-6 text-sm text-slate-500">
          — District Education Officer, Pune ZP
        </footer>
      </blockquote>

      <div className="mt-12 rounded-2xl bg-[var(--dhwani-navy)] px-8 py-10 text-center text-white">
        <h2 className="text-xl font-bold">3 languages live · 47 schools piloted · 24k+ learners</h2>
        <Link
          href="/dashboard"
          className="mt-6 inline-block rounded-full bg-white px-6 py-3 text-sm font-semibold text-[var(--dhwani-navy)]"
        >
          Open console
        </Link>
      </div>
    </section>
  );
}
