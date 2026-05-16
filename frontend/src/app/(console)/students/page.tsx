import { getLearners, type LearnerSummary } from "@/lib/api";

export const dynamic = "force-dynamic";

const LANG_LABEL: Record<string, string> = {
  hi: "Hindi",
  mr: "Marathi",
  pa: "Punjabi",
  en: "English",
};

export default async function StudentsPage() {
  let learners: LearnerSummary[] = [];
  try {
    learners = await getLearners();
  } catch {
    /* API offline */
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Learners</h1>
        <p className="mt-1 text-sm text-slate-500">
          LMS profiles with nudge engine evaluation (Module 2 — live from FastAPI).
        </p>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200">
          <thead className="bg-slate-50">
            <tr>
              <th className="py-3.5 pl-6 text-left text-sm font-semibold text-slate-900">ID</th>
              <th className="px-3 py-3.5 text-left text-sm font-semibold text-slate-900">Name</th>
              <th className="px-3 py-3.5 text-left text-sm font-semibold text-slate-900">Language</th>
              <th className="px-3 py-3.5 text-left text-sm font-semibold text-slate-900">
                Completion
              </th>
              <th className="px-3 py-3.5 text-left text-sm font-semibold text-slate-900">
                Inactive (days)
              </th>
              <th className="px-3 py-3.5 text-left text-sm font-semibold text-slate-900">Nudge</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {learners.map((l) => (
              <tr key={l.learner_id}>
                <td className="whitespace-nowrap py-4 pl-6 text-sm font-mono text-slate-600">
                  {l.learner_id}
                </td>
                <td className="px-3 py-4 text-sm font-medium text-slate-900">{l.name}</td>
                <td className="px-3 py-4 text-sm text-slate-600">
                  {LANG_LABEL[l.preferred_language] ?? l.preferred_language}
                </td>
                <td className="px-3 py-4 text-sm text-slate-600">
                  {l.completion_percentage.toFixed(0)}%
                </td>
                <td className="px-3 py-4 text-sm text-slate-600">{l.days_inactive}</td>
                <td className="px-3 py-4 text-sm">
                  {l.should_nudge ? (
                    <span className="inline-flex rounded-md bg-amber-50 px-2 py-1 text-xs font-medium text-amber-800 ring-1 ring-amber-600/20">
                      {l.nudge_type?.replace(/_/g, " ") ?? "yes"}
                    </span>
                  ) : (
                    <span className="text-slate-400">—</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {learners.length === 0 && (
          <p className="p-8 text-center text-sm text-slate-500">
            Start the API on port 8000 to load mock LMS learners.
          </p>
        )}
      </div>
    </div>
  );
}
