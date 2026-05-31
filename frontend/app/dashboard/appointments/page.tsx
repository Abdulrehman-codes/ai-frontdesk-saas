"use client";

import { useEffect, useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { api } from "@/lib/api";

type Appt = { id: string; slot_start: string; slot_end: string; status: string; lead_id: string | null };

const statusColor: Record<string, string> = {
  confirmed: "bg-green-100 text-green-700",
  cancelled: "bg-red-100 text-red-700",
  rescheduled: "bg-yellow-100 text-yellow-700",
};

export default function AppointmentsPage() {
  const [appts, setAppts] = useState<Appt[]>([]);
  const [token, setToken] = useState<string | null>(null);
  const supabase = createClient();

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (session) {
        setToken(session.access_token);
        api.getAppointments(session.access_token).then(setAppts).catch(console.error);
      }
    });
  }, []);

  async function handleCancel(id: string) {
    if (!token) return;
    const base = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
    await fetch(`${base}/bookings/appointments/${id}/cancel`, {
      method: "PATCH",
      headers: { Authorization: `Bearer ${token}` },
    });
    setAppts((prev) => prev.map((a) => (a.id === id ? { ...a, status: "cancelled" } : a)));
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Appointments</h1>

      <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b">
          <h2 className="text-base font-semibold text-gray-900">All appointments ({appts.length})</h2>
        </div>
        {appts.length === 0 ? (
          <p className="text-sm text-gray-400 text-center py-12">No appointments yet.</p>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase tracking-wide">Start</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase tracking-wide">End</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase tracking-wide">Status</th>
                <th className="px-6 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y">
              {appts.map((appt) => (
                <tr key={appt.id} className="hover:bg-gray-50">
                  <td className="px-6 py-3 text-gray-900">
                    {new Date(appt.slot_start).toLocaleString()}
                  </td>
                  <td className="px-6 py-3 text-gray-500">
                    {new Date(appt.slot_end).toLocaleTimeString()}
                  </td>
                  <td className="px-6 py-3">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${statusColor[appt.status] || "bg-gray-100"}`}>
                      {appt.status}
                    </span>
                  </td>
                  <td className="px-6 py-3 text-right">
                    {appt.status === "confirmed" && (
                      <button
                        onClick={() => handleCancel(appt.id)}
                        className="text-xs text-red-500 hover:text-red-700 transition-colors"
                      >
                        Cancel
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
