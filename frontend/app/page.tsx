import Link from "next/link";

export default function Home() {
  return (
    <div className="flex flex-col min-h-screen bg-gradient-to-br from-indigo-50 via-white to-purple-50">
      {/* Header */}
      <header className="px-6 py-4 flex items-center justify-between border-b bg-white/80 backdrop-blur">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-indigo-600 rounded-lg flex items-center justify-center">
            <span className="text-white font-bold text-sm">AI</span>
          </div>
          <span className="font-semibold text-gray-900">FrontDesk AI</span>
        </div>
        <div className="flex items-center gap-3">
          <Link href="/auth/login" className="text-sm text-gray-600 hover:text-gray-900 transition-colors">
            Sign in
          </Link>
          <Link
            href="/auth/signup"
            className="text-sm bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 transition-colors"
          >
            Get started
          </Link>
        </div>
      </header>

      {/* Hero */}
      <main className="flex-1 flex flex-col items-center justify-center text-center px-4 py-20">
        <div className="inline-flex items-center gap-2 bg-indigo-50 text-indigo-700 text-sm font-medium px-3 py-1 rounded-full mb-6">
          <span className="w-2 h-2 bg-indigo-500 rounded-full animate-pulse" />
          Multi-tenant · RAG · Voice · Bookings
        </div>

        <h1 className="text-5xl font-bold text-gray-900 tracking-tight max-w-2xl mb-4">
          Your business deserves an{" "}
          <span className="text-indigo-600">AI front desk</span>
        </h1>
        <p className="text-xl text-gray-500 max-w-xl mb-10">
          Give every service business their own AI agent that answers questions,
          books appointments, and captures leads — 24/7.
        </p>

        <div className="flex flex-col sm:flex-row gap-3">
          <Link
            href="/auth/signup"
            className="px-6 py-3 bg-indigo-600 text-white font-medium rounded-xl hover:bg-indigo-700 transition-colors shadow-md"
          >
            Start for free
          </Link>
          <Link
            href="/widget/demo"
            className="px-6 py-3 bg-white text-gray-700 font-medium rounded-xl border hover:bg-gray-50 transition-colors shadow-sm"
          >
            Try the live demo
          </Link>
        </div>

        {/* Feature cards */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 mt-20 max-w-3xl w-full text-left">
          {[
            {
              title: "RAG Knowledge Base",
              desc: "Upload PDFs, URLs, or text. Your agent answers grounded in your docs — never hallucinates.",
              icon: "📚",
            },
            {
              title: "Smart Booking",
              desc: "Checks real availability, prevents double-booking, and creates calendar events automatically.",
              icon: "📅",
            },
            {
              title: "Voice + Chat",
              desc: "Push-to-talk voice and typed chat — same AI backend, same context, seamless handoff.",
              icon: "🎙️",
            },
          ].map((f) => (
            <div key={f.title} className="bg-white rounded-2xl p-6 border shadow-sm">
              <div className="text-3xl mb-3">{f.icon}</div>
              <h3 className="font-semibold text-gray-900 mb-1">{f.title}</h3>
              <p className="text-sm text-gray-500 leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </main>

      {/* Footer */}
      <footer className="text-center text-sm text-gray-400 py-6 border-t bg-white/80">
        Built with Next.js · FastAPI · LangGraph · pgvector · Gemini 2.5 Flash
      </footer>
    </div>
  );
}
