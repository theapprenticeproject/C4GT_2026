"use client";

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";
import { Download, Filter } from "lucide-react";

const langData = [
  { name: 'Hindi', value: 4500, color: '#3b82f6' },
  { name: 'English', value: 3200, color: '#10b981' },
  { name: 'Marathi', value: 2800, color: '#f59e0b' },
  { name: 'Telugu', value: 1980, color: '#8b5cf6' },
];

const abData = [
  { name: 'Variant A (Formal)', conversion: 42, color: '#94a3b8' },
  { name: 'Variant B (Casual)', conversion: 58, color: '#3b82f6' },
];

export default function AnalyticsPage() {
  return (
    <div className="space-y-6">
      <div className="sm:flex sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-gray-900">
            Analytics & Insights
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Deep dive into language distribution, A/B testing results, and system performance.
          </p>
        </div>
        <div className="mt-4 flex gap-3 sm:mt-0">
          <button type="button" className="inline-flex items-center rounded-md bg-white px-3 py-2 text-sm font-semibold text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 hover:bg-gray-50">
            <Filter className="-ml-0.5 mr-1.5 h-4 w-4 text-gray-400" aria-hidden="true" />
            Last 30 Days
          </button>
          <button type="button" className="inline-flex items-center rounded-md bg-white px-3 py-2 text-sm font-semibold text-gray-900 shadow-sm ring-1 ring-inset ring-gray-300 hover:bg-gray-50">
            <Download className="-ml-0.5 mr-1.5 h-4 w-4 text-gray-400" aria-hidden="true" />
            Export Report
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Language Distribution */}
        <div className="border border-gray-200 bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-6">Language Distribution</h2>
          <div className="h-[300px] w-full flex items-center">
            <div className="w-1/2 h-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={langData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {langData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <RechartsTooltip contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="w-1/2 pl-8 space-y-4">
              {langData.map((item, i) => (
                <div key={i} className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }}></div>
                    <span className="text-sm font-medium text-gray-700">{item.name}</span>
                  </div>
                  <span className="text-sm text-gray-500">{item.value.toLocaleString()}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* A/B Test Results */}
        <div className="border border-gray-200 bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-6">A/B Test: Call Introduction Script</h2>
          <div className="h-[200px] w-full mt-8">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={abData} layout="vertical" margin={{ top: 0, right: 30, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e5e7eb" />
                <XAxis type="number" axisLine={false} tickLine={false} tick={{ fill: "#6b7280", fontSize: 12 }} />
                <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{ fill: "#374151", fontSize: 13, fontWeight: 500 }} width={140} />
                <RechartsTooltip cursor={{ fill: "transparent" }} contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }} />
                <Bar dataKey="conversion" radius={[0, 4, 4, 0]} barSize={32}>
                  {abData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-6 text-sm text-gray-600 bg-blue-50 p-4 rounded-lg border border-blue-100">
            <strong>Insight:</strong> The casual introductory script (Variant B) resulted in a <strong>16% higher</strong> engagement rate than the formal script.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="border border-gray-200 bg-white rounded-xl shadow-sm p-6">
          <h3 className="text-sm font-medium text-gray-500 mb-2">Average Call Duration</h3>
          <p className="text-3xl font-bold text-gray-900">01:42 <span className="text-sm font-normal text-gray-500 ml-2">minutes</span></p>
        </div>
        <div className="border border-gray-200 bg-white rounded-xl shadow-sm p-6">
          <h3 className="text-sm font-medium text-gray-500 mb-2">Parent Escalation Rate</h3>
          <p className="text-3xl font-bold text-gray-900">8.4% <span className="text-sm font-medium text-emerald-600 ml-2">↓ 2.1%</span></p>
        </div>
        <div className="border border-gray-200 bg-white rounded-xl shadow-sm p-6">
          <h3 className="text-sm font-medium text-gray-500 mb-2">Retry Success Rate</h3>
          <p className="text-3xl font-bold text-gray-900">42.8% <span className="text-sm font-medium text-emerald-600 ml-2">↑ 5.4%</span></p>
        </div>
      </div>
    </div>
  );
}
