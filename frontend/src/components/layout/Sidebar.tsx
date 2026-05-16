"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Users,
  MessageSquare,
  Megaphone,
  BarChart3,
  Settings,
  Phone,
  Radio,
} from "lucide-react";

const navigation = [
  { name: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { name: "Live calls", href: "/logs", icon: Radio },
  { name: "Learners", href: "/students", icon: Users },
  { name: "Conversation logs", href: "/logs", icon: MessageSquare },
  { name: "Campaigns", href: "/campaigns", icon: Megaphone },
  { name: "Analytics", href: "/analytics", icon: BarChart3 },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <div className="flex h-full w-64 flex-col border-r border-slate-200 bg-white">
      <div className="flex h-16 shrink-0 items-center gap-2.5 border-b border-slate-200 px-5">
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[var(--dhwani-navy)] text-white">
          <Phone className="h-4 w-4" />
        </span>
        <span className="text-lg font-bold text-slate-900">Dhwani</span>
      </div>
      <nav className="flex-1 space-y-1 px-3 py-5">
        {navigation.map((item) => {
          const isActive =
            pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href));
          return (
            <Link
              key={item.name}
              href={item.href}
              className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                isActive
                  ? "bg-blue-50 text-blue-700"
                  : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
              }`}
            >
              <item.icon
                className={`h-5 w-5 ${isActive ? "text-blue-600" : "text-slate-400"}`}
              />
              {item.name}
            </Link>
          );
        })}
      </nav>
      <div className="border-t border-slate-200 p-4">
        <p className="text-xs font-medium text-slate-500">TAP — Pilot district</p>
        <p className="text-xs text-slate-400">Pune Zilha Parishad</p>
        <Link
          href="/"
          className="mt-3 flex items-center gap-2 text-xs text-blue-600 hover:underline"
        >
          ← Marketing site
        </Link>
        <Link
          href="/settings"
          className="mt-3 flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-slate-600 hover:bg-slate-50"
        >
          <Settings className="h-4 w-4" />
          Settings
        </Link>
      </div>
    </div>
  );
}
