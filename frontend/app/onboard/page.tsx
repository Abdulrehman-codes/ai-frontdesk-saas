"use client";

import { useState, useEffect } from "react";
import { createClient } from "@/lib/supabase/client";
import { useRouter } from "next/navigation";

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export default function OnboardPage() {
  const [businessName, setBusinessName] = useState("");
  const [vertical, setVertical] = useState("frontdesk");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const supabase = createClient();
  const router = useRouter();

  // Pre-fill business name from signup metadata
  useEffect(() => {
    supabase.auth.getUser().then(({ data: { user } }) => {
      const name = user?.user_metadata?.business_name;
      if (name) setBusinessName(name);
    });
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    const { data: { session } } = await supabase.auth.getSession();
    if (!session) {
      router.push("/auth/login");
      return;
    }

    try {
      const res = await fetch(`${BASE}/onboard`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.access_token}`,
        },
        body: JSON.stringify({ business_name: businessName, vertical }),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Onboarding failed");

      // Sign out and back in so the JWT picks up the new tenant_id
      await supabase.auth.signOut();
      router.push("/auth/login?msg=setup-complete");
    } catch (err: any) {
      setError(err.message);
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-indigo-50 to-white px-4">
      <div className="w-full max-w-sm bg-white rounded-2xl shadow-lg p-8 border">
        <div className="flex items-center gap-2 mb-6">
          <div className="w-8 h-8 bg-indigo-600 rounded-lg flex items-center justify-center">
            <span className="text-white font-bold text-sm">AI</span>
          </div>
          <span className="font-semibold text-gray-900">FrontDesk AI</span>
        </div>

        <h1 className="text-xl font-bold text-gray-900 mb-1">Set up your workspace</h1>
        <p className="text-sm text-gray-500 mb-6">Tell us about your business to personalise your AI agent.</p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Business name</label>
            <input
              type="text"
              required
              value={businessName}
              onChange={(e) => setBusinessName(e.target.value)}
              className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="Acme Clinic"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Business type</label>
            <select
              value={vertical}
              onChange={(e) => setVertical(e.target.value)}
              className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="frontdesk">General front desk</option>
              <option value="clinic">Medical / Dental clinic</option>
              <option value="legal">Law firm / Legal intake</option>
              <option value="home-services">Home services / Trades</option>
              <option value="real-estate">Real estate</option>
            </select>
          </div>

          {error && <p className="text-sm text-red-500">{error}</p>}

          <button
            type="submit"
            disabled={loading || !businessName.trim()}
            className="w-full bg-indigo-600 text-white py-2.5 rounded-lg text-sm font-medium hover:bg-indigo-700 transition-colors disabled:opacity-60"
          >
            {loading ? "Setting up…" : "Create workspace"}
          </button>
        </form>

        <p className="text-xs text-gray-400 text-center mt-4">
          You&apos;ll be signed out briefly so your session refreshes.
        </p>
      </div>
    </div>
  );
}
