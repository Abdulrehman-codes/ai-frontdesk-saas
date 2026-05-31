import { createClient } from "@/lib/supabase/server";

async function fetchAnalytics(token: string) {
  const base = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
  const res = await fetch(`${base}/analytics/summary`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!res.ok) return null;
  return res.json();
}

export default async function DashboardPage() {
  const supabase = await createClient();
  const { data: { session } } = await supabase.auth.getSession();
  const analytics = session ? await fetchAnalytics(session.access_token) : null;

  const stats = [
    {
      label: "Total Conversations",
      value: analytics?.total_conversations ?? "—",
      icon: "💬",
      color: "bg-blue-50 text-blue-700",
    },
    {
      label: "Deflection Rate",
      value: analytics ? `${analytics.deflection_rate_pct}%` : "—",
      icon: "📉",
      color: "bg-green-50 text-green-700",
    },
    {
      label: "Leads Captured",
      value: analytics?.total_leads ?? "—",
      icon: "👤",
      color: "bg-purple-50 text-purple-700",
    },
    {
      label: "Bookings",
      value: analytics?.total_bookings ?? "—",
      icon: "📅",
      color: "bg-orange-50 text-orange-700",
    },
  ];

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Overview</h1>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {stats.map((s) => (
          <div key={s.label} className="bg-white rounded-xl border p-5 shadow-sm">
            <div className={`inline-flex items-center justify-center w-10 h-10 rounded-lg ${s.color} text-xl mb-3`}>
              {s.icon}
            </div>
            <p className="text-2xl font-bold text-gray-900">{s.value}</p>
            <p className="text-sm text-gray-500 mt-0.5">{s.label}</p>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-xl border p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-gray-900 mb-1">Quick links</h2>
        <p className="text-sm text-gray-500 mb-4">Jump to the most useful sections.</p>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {[
            { href: "/dashboard/kb", label: "Manage Knowledge Base", icon: "📚" },
            { href: "/dashboard/appointments", label: "View Appointments", icon: "📅" },
            { href: "/widget/demo", label: "Open Live Demo Widget", icon: "🤖" },
          ].map((l) => (
            <a
              key={l.href}
              href={l.href}
              className="flex items-center gap-2 px-4 py-3 border rounded-lg hover:bg-gray-50 transition-colors text-sm font-medium text-gray-700"
            >
              <span>{l.icon}</span> {l.label}
            </a>
          ))}
        </div>
      </div>
    </div>
  );
}
