import ChatWidget from "@/components/chat/ChatWidget";

export default function DemoPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 to-white flex flex-col items-center justify-center p-4">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Live Demo</h1>
        <p className="text-gray-500 text-sm">
          Chat or speak with the AI front desk. Try asking about services, booking, or hours.
        </p>
      </div>
      <ChatWidget tenantId="demo" />
    </div>
  );
}
