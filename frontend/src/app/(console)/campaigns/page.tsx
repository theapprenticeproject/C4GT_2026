import { Plus, Calendar, Settings, Play, Users } from "lucide-react";

export default function CampaignsPage() {
  return (
    <div className="space-y-6">
      <div className="sm:flex sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-gray-900">
            Campaign & Nudge Management
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Create and schedule automated voice campaigns with targeted learner groups and retry rules.
          </p>
        </div>
        <div className="mt-4 sm:mt-0">
          <button
            type="button"
            className="inline-flex items-center rounded-md bg-blue-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-500"
          >
            <Plus className="-ml-0.5 mr-1.5 h-5 w-5" aria-hidden="true" />
            New Campaign
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Campaign List */}
        <div className="lg:col-span-2 space-y-4">
          {[
            { name: "Module 3 Overdue Reminder", target: "Grade 10 Inactive", scheduled: "Daily at 4:00 PM", status: "Active", progress: 68 },
            { name: "Low Attendance Nudge", target: "All Grades < 75%", scheduled: "Fridays at 5:00 PM", status: "Active", progress: 45 },
            { name: "Welcome Call", target: "New Enrollments", scheduled: "On Enrollment", status: "Paused", progress: 0 },
          ].map((campaign, i) => (
            <div key={i} className="border border-gray-200 bg-white rounded-xl shadow-sm p-6 hover:border-blue-300 transition-colors cursor-pointer">
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h3 className="text-lg font-semibold text-gray-900">{campaign.name}</h3>
                  <div className="flex items-center gap-4 mt-2 text-sm text-gray-500">
                    <span className="flex items-center gap-1"><Users className="h-4 w-4" /> {campaign.target}</span>
                    <span className="flex items-center gap-1"><Calendar className="h-4 w-4" /> {campaign.scheduled}</span>
                  </div>
                </div>
                <span className={`inline-flex items-center rounded-md px-2.5 py-1 text-sm font-medium ${
                  campaign.status === 'Active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
                }`}>
                  {campaign.status}
                </span>
              </div>
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-gray-500">Campaign Progress</span>
                  <span className="font-medium text-gray-900">{campaign.progress}%</span>
                </div>
                <div className="w-full bg-gray-100 rounded-full h-2">
                  <div className={`h-2 rounded-full ${campaign.status === 'Active' ? 'bg-blue-600' : 'bg-gray-400'}`} style={{ width: `${campaign.progress}%` }}></div>
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Campaign Settings Form (Static Preview) */}
        <div className="lg:col-span-1">
          <div className="border border-gray-200 bg-white rounded-xl shadow-sm p-6 sticky top-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
              <Settings className="h-5 w-5 text-gray-400" /> Quick Config
            </h3>
            
            <form className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Target Group</label>
                <select className="block w-full rounded-md border-0 py-1.5 text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 focus:ring-2 focus:ring-inset focus:ring-blue-600 sm:text-sm sm:leading-6 outline-none">
                  <option>Grade 10 Inactive</option>
                  <option>Low Attendance (&lt;75%)</option>
                  <option>High Performers</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Primary Language</label>
                <select className="block w-full rounded-md border-0 py-1.5 text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 focus:ring-2 focus:ring-inset focus:ring-blue-600 sm:text-sm sm:leading-6 outline-none">
                  <option>Auto-detect from Profile</option>
                  <option>Hindi</option>
                  <option>English</option>
                  <option>Marathi</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Retry Rules</label>
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <input type="checkbox" defaultChecked className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-600" />
                    <span className="text-sm text-gray-600">Retry on Voicemail (max 3)</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <input type="checkbox" defaultChecked className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-600" />
                    <span className="text-sm text-gray-600">Wait 24h between retries</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <input type="checkbox" className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-600" />
                    <span className="text-sm text-gray-600">Escalate to parent after 3 fails</span>
                  </div>
                </div>
              </div>

              <div className="pt-4 border-t border-gray-200">
                <button type="button" className="w-full inline-flex justify-center items-center gap-2 rounded-md bg-white px-3 py-2 text-sm font-semibold text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 hover:bg-gray-50">
                  <Play className="h-4 w-4 text-green-600" /> Run Test Call
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
