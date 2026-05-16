import Link from "next/link";
import { Phone, TrendingUp, ArrowUpRight, Wand2, AlertTriangle } from "lucide-react";
import { getDashboardOverview } from "@/lib/api";
import { KPICard } from "@/components/dashboard/KPICard";
import { ReengagementChart } from "@/components/dashboard/ReengagementChart";

export const dynamic = "force-dynamic";

export default async function ConsoleDashboardPage() {
  let data;
  let error: string | null = null;

  try {
    data = await getDashboardOverview();
  } catch (e) {
    error = e instanceof Error ? e.message : "Backend unavailable";
    data = null;
  }

  if (error || !data) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-8 text-center">
        <p className="font-semibold text-amber-900">Cannot reach TAP Voice Agent API</p>
        <p className="mt-2 text-sm text-amber-800">{error}</p>
        <p className="mt-4 text-sm text-slate-600">
          Start the backend:{" "}
          <code className="rounded bg-white px-2 py-1">uvicorn app.main:app --reload --port 8000</code>
        </p>
      </div>
    );
  }

  const { kpis, live_calls, language_shares, reengagement_curve, escalations, lms_mode } =
    data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-sm text-slate-500">{data.greeting_date}</p>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Good morning, Aarti
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            LMS: <span className="font-medium text-emerald-700">{lms_mode}</span> · Module 1 & 2
            active
          </p>
        </div>
        <Link
          href="/campaigns"
          className="inline-flex items-center gap-2 rounded-lg bg-[var(--dhwani-navy)] px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-slate-800"
        >
          <Phone className="h-4 w-4" />
          New campaign
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <KPICard
          title="Calls Today"
          value={kpis.calls_today.toLocaleString()}
          icon={Phone}
          trend={kpis.calls_today_delta}
          trendUp
        />
        <KPICard
          title="Pickup Rate"
          value={`${kpis.pickup_rate}%`}
          icon={TrendingUp}
          trend={kpis.pickup_rate_delta}
          trendUp
        />
        <KPICard
          title="Returned to Learning"
          value={kpis.returned_to_learning.toLocaleString()}
          icon={ArrowUpRight}
          trend={kpis.returned_delta}
          trendUp
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Live calls</h2>
          <ul className="mt-4 divide-y divide-slate-100">
            {live_calls.map((call) => (
              <li
                key={call.learner_id}
                className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm"
              >
                <span className="font-medium text-slate-900">{call.student_name}</span>
                <span className="text-slate-500">{call.module}</span>
                <span className="font-medium text-slate-700">{call.language_label}</span>
                <span className="text-slate-500">{call.duration}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Languages today</h2>
          <div className="mt-5 space-y-4">
            {language_shares.map((lang) => (
              <div key={lang.language}>
                <div className="mb-1 flex justify-between text-sm">
                  <span>{lang.label}</span>
                  <span className="font-medium">{lang.percentage}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-blue-500"
                    style={{ width: `${lang.percentage}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
          <p className="mt-6 flex items-center gap-2 text-xs text-slate-500">
            <Wand2 className="h-3.5 w-3.5" />
            Auto-detect on for all calls
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">
            Re-engagement curve — 14 days
          </h2>
          <ReengagementChart data={reengagement_curve} />
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Escalations</h2>
            <span className="rounded-full bg-orange-100 px-2.5 py-0.5 text-xs font-semibold text-orange-800">
              {escalations.length} pending
            </span>
          </div>
          <ul className="mt-4 space-y-4">
            {escalations.map((e) => (
              <li key={e.learner_id} className="flex gap-3 text-sm">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-orange-500" />
                <div>
                  <p className="font-medium text-slate-900">
                    {e.student_name}, {e.grade}
                  </p>
                  <p className="text-slate-500">— {e.reason}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
