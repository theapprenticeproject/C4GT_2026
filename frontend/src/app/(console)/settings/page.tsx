import { getHealth } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function SettingsPage() {
  let health;
  try {
    health = await getHealth();
  } catch {
    health = null;
  }

  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">Settings</h1>
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="font-semibold text-slate-900">API health</h2>
        {health ? (
          <dl className="mt-4 space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-slate-500">Status</dt>
              <dd className="font-medium text-emerald-700">{health.status}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Version</dt>
              <dd>{health.version}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">LMS adapter</dt>
              <dd>{health.checks.lms_adapter}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Voice provider</dt>
              <dd>{health.checks.voice_provider}</dd>
            </div>
          </dl>
        ) : (
          <p className="mt-4 text-sm text-amber-700">Backend offline — run uvicorn on port 8000.</p>
        )}
      </div>
    </div>
  );
}
