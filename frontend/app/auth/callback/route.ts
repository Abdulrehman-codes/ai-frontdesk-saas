import { createClient } from "@/lib/supabase/server";
import { NextResponse } from "next/server";

export async function GET(request: Request) {
  const { searchParams, origin } = new URL(request.url);
  const code = searchParams.get("code");

  if (code) {
    const supabase = await createClient();
    const { data } = await supabase.auth.exchangeCodeForSession(code);

    // New user: no tenant_id in app_metadata yet → go to onboarding
    const tenantId = data.user?.app_metadata?.tenant_id;
    if (!tenantId) {
      return NextResponse.redirect(`${origin}/onboard`);
    }
  }

  return NextResponse.redirect(`${origin}/dashboard`);
}
