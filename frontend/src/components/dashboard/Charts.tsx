"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
} from "recharts";

const data = [
  { name: "Mon", calls: 400, success: 240 },
  { name: "Tue", calls: 300, success: 139 },
  { name: "Wed", calls: 200, success: 980 },
  { name: "Thu", calls: 278, success: 390 },
  { name: "Fri", calls: 189, success: 480 },
  { name: "Sat", calls: 239, success: 380 },
  { name: "Sun", calls: 349, success: 430 },
];

export function EngagementChart() {
  return (
    <div className="h-[300px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e7eb" />
          <XAxis
            dataKey="name"
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#6b7280", fontSize: 12 }}
            dy={10}
          />
          <YAxis
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#6b7280", fontSize: 12 }}
          />
          <Tooltip
            cursor={{ fill: "#f3f4f6" }}
            contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }}
          />
          <Bar dataKey="calls" fill="#bfdbfe" radius={[4, 4, 0, 0]} name="Total Calls" />
          <Bar dataKey="success" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Successful" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

const trendData = [
  { name: "Week 1", rate: 45 },
  { name: "Week 2", rate: 52 },
  { name: "Week 3", rate: 49 },
  { name: "Week 4", rate: 65 },
  { name: "Week 5", rate: 72 },
];

export function ReturnToLearningChart() {
  return (
    <div className="h-[300px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={trendData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e7eb" />
          <XAxis
            dataKey="name"
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#6b7280", fontSize: 12 }}
            dy={10}
          />
          <YAxis
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#6b7280", fontSize: 12 }}
          />
          <Tooltip
            contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }}
          />
          <Line
            type="monotone"
            dataKey="rate"
            stroke="#10b981"
            strokeWidth={3}
            dot={{ r: 4, fill: "#10b981", strokeWidth: 2, stroke: "#fff" }}
            activeDot={{ r: 6 }}
            name="Return Rate (%)"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
