import Link from "next/link";
import {
  Globe2,
  GraduationCap,
  MessageCircle,
  Phone,
  BarChart3,
  Radio,
} from "lucide-react";

const metrics = [
  { value: "+38%", label: "return-to-learning" },
  { value: "2:41", label: "avg call duration" },
  { value: "12,400", label: "automated interactions" },
];

const features = [
  {
    title: "Auto language detection",
    description: "Hindi, Marathi, Punjabi, and English — detected on the first utterance.",
    large: true,
    icon: Globe2,
  },
  {
    title: "LMS-aware nudging",
    description: "Pulls progress and pending tasks from Frappe LMS before every call.",
    icon: GraduationCap,
  },
  {
    title: "WhatsApp + Telephony",
    description: "Reach learners on the channel they already use.",
    icon: MessageCircle,
  },
  {
    title: "Escalation logic",
    description: "Routes complex cases to human counsellors automatically.",
    icon: Phone,
  },
  {
    title: "Experiment & measure",
    description: "A/B test nudge scripts and track return-to-learning within 48 hours.",
    icon: BarChart3,
  },
  {
    title: "Outbound at scale",
    description: "Queue thousands of calls with retry and Redis-backed workers.",
    icon: Radio,
  },
];

const steps = [
  { step: "1", title: "Signal from LMS", text: "Triggered by inactivity or pending assignments." },
  { step: "2", title: "Context assembled", text: "Student name, language, and pending task fetched." },
  { step: "3", title: "Voice agent dials", text: "AI-generated call in Hindi, Marathi, or Punjabi." },
  { step: "4", title: "Action recorded", text: "Outcome synced back to TAP LMS." },
];

export default function LandingPage() {
  return (
    <>
      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8 lg:py-24">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <h1 className="text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl lg:text-[3.25rem] lg:leading-tight">
              The phone rings in their{" "}
              <span className="text-[var(--dhwani-sky)]">language</span>. The learner comes back.
            </h1>
            <p className="mt-6 text-lg text-slate-600 leading-relaxed">
              Dhwani is TAP&apos;s AI voice agent for Hindi, Marathi, and Punjabi — calling students
              and parents to explain tasks, answer questions, and bring stalled learners back to
              project-based learning.
            </p>
            <div className="mt-8 flex flex-wrap gap-4">
              <Link
                href="/dashboard"
                className="rounded-full bg-[var(--dhwani-navy)] px-6 py-3 text-sm font-semibold text-white shadow-md hover:bg-slate-800"
              >
                Launch campaign
              </Link>
              <a
                href="#how-it-works"
                className="rounded-full border border-slate-300 bg-white px-6 py-3 text-sm font-semibold text-slate-800 hover:bg-slate-50"
              >
                See how it works
              </a>
            </div>
          </div>

          <div className="space-y-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-lg">
              <div className="mb-4 flex items-center justify-between text-sm text-slate-500">
                <span className="font-medium text-slate-800">Aanya P. · Live call</span>
                <span>2:14 · मराठी</span>
              </div>
              <div className="space-y-3">
                <div className="rounded-xl bg-slate-100 px-4 py-2.5 text-sm text-slate-700">
                  नमस्कार Aanya! तुमचा Spoken English Module 3 अजून पूर्ण झालेला नाही…
                </div>
                <div className="ml-8 rounded-xl bg-blue-50 px-4 py-2.5 text-sm text-slate-800">
                  हो, मी आज संध्याकाळी login करेन.
                </div>
                <div className="rounded-xl bg-slate-100 px-4 py-2.5 text-sm text-slate-600">
                  Excellent! I&apos;ll note that you&apos;ll return today.
                </div>
              </div>
            </div>
            <div className="grid grid-cols-3 gap-3">
              {metrics.map((m) => (
                <div
                  key={m.label}
                  className="rounded-xl border border-slate-200 bg-white p-4 text-center shadow-sm"
                >
                  <p className="text-lg font-bold text-[var(--dhwani-navy)]">{m.value}</p>
                  <p className="mt-1 text-xs text-slate-500">{m.label}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="border-y border-slate-200 bg-white py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-center text-3xl font-bold text-slate-900">
            One voice layer. Every learner.
          </h2>
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {features.map((f) => (
              <div
                key={f.title}
                className={`rounded-2xl border border-slate-200 p-6 shadow-sm ${
                  f.large ? "sm:col-span-2 lg:col-span-1 lg:row-span-2 bg-slate-50" : "bg-white"
                }`}
              >
                <f.icon className="h-6 w-6 text-[var(--dhwani-sky)]" />
                <h3 className="mt-4 text-lg font-semibold text-slate-900">{f.title}</h3>
                <p className="mt-2 text-sm text-slate-600">{f.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="how-it-works" className="py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-center text-3xl font-bold text-slate-900">
            From silent learner to &ldquo;let&apos;s start&rdquo; — in one call.
          </h2>
          <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {steps.map((s) => (
              <div
                key={s.step}
                className="rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-sm"
              >
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-[var(--dhwani-navy)] text-sm font-bold text-white">
                  {s.step}
                </span>
                <h3 className="mt-4 font-semibold text-slate-900">{s.title}</h3>
                <p className="mt-2 text-sm text-slate-600">{s.text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 pb-20 sm:px-6 lg:px-8">
        <div className="rounded-2xl bg-[var(--dhwani-navy)] px-8 py-12 text-center text-white sm:px-12">
          <h2 className="text-2xl font-bold sm:text-3xl">
            Ready to call back the next 100,000 learners?
          </h2>
          <p className="mx-auto mt-4 max-w-xl text-blue-100">
            See field results from 47 government schools across three states.
          </p>
          <Link
            href="/impact"
            className="mt-8 inline-block rounded-full bg-white px-6 py-3 text-sm font-semibold text-[var(--dhwani-navy)] hover:bg-blue-50"
          >
            Read the impact report
          </Link>
        </div>
      </section>
    </>
  );
}
