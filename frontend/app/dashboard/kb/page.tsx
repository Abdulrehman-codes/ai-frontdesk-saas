"use client";

import { useEffect, useState, useRef } from "react";
import { createClient } from "@/lib/supabase/client";
import { api } from "@/lib/api";

type Doc = { id: string; title: string; source: string; status: string };

export default function KBPage() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [token, setToken] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [textTitle, setTextTitle] = useState("");
  const [textContent, setTextContent] = useState("");
  const [urlInput, setUrlInput] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  const supabase = createClient();

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (session) {
        setToken(session.access_token);
        api.getDocuments(session.access_token).then(setDocs).catch(console.error);
      }
    });
  }, []);

  async function handleIngestText(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setUploading(true);
    try {
      await api.ingestText(token, textTitle, textContent);
      setTextTitle("");
      setTextContent("");
      const updated = await api.getDocuments(token);
      setDocs(updated);
    } catch (err: any) {
      alert(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleIngestURL(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !urlInput) return;
    setUploading(true);
    const base = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
    try {
      await fetch(`${base}/ingest/url`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ url: urlInput }),
      });
      setUrlInput("");
      const updated = await api.getDocuments(token);
      setDocs(updated);
    } catch (err: any) {
      alert(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(id: string) {
    if (!token) return;
    await api.deleteDocument(token, id);
    setDocs((prev) => prev.filter((d) => d.id !== id));
  }

  const statusColor: Record<string, string> = {
    ready: "bg-green-100 text-green-700",
    processing: "bg-yellow-100 text-yellow-700",
    error: "bg-red-100 text-red-700",
    pending: "bg-gray-100 text-gray-600",
  };

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Knowledge Base</h1>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* Add plain text */}
        <div className="bg-white rounded-xl border p-6 shadow-sm">
          <h2 className="text-base font-semibold text-gray-900 mb-4">Add plain text</h2>
          <form onSubmit={handleIngestText} className="space-y-3">
            <input
              type="text"
              placeholder="Document title"
              required
              value={textTitle}
              onChange={(e) => setTextTitle(e.target.value)}
              className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <textarea
              placeholder="Paste your content here…"
              required
              rows={5}
              value={textContent}
              onChange={(e) => setTextContent(e.target.value)}
              className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
            />
            <button
              type="submit"
              disabled={uploading}
              className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-60 transition-colors"
            >
              {uploading ? "Ingesting…" : "Add document"}
            </button>
          </form>
        </div>

        {/* Add URL */}
        <div className="bg-white rounded-xl border p-6 shadow-sm">
          <h2 className="text-base font-semibold text-gray-900 mb-4">Add URL</h2>
          <form onSubmit={handleIngestURL} className="space-y-3">
            <input
              type="url"
              placeholder="https://yoursite.com/faq"
              required
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <button
              type="submit"
              disabled={uploading}
              className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-60 transition-colors"
            >
              {uploading ? "Fetching…" : "Ingest URL"}
            </button>
          </form>
        </div>
      </div>

      {/* Document list */}
      <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b">
          <h2 className="text-base font-semibold text-gray-900">Documents ({docs.length})</h2>
        </div>
        {docs.length === 0 ? (
          <p className="text-sm text-gray-400 text-center py-12">No documents yet. Add one above.</p>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase tracking-wide">Title</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase tracking-wide">Source</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase tracking-wide">Status</th>
                <th className="px-6 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y">
              {docs.map((doc) => (
                <tr key={doc.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-6 py-3 font-medium text-gray-900 truncate max-w-xs">{doc.title}</td>
                  <td className="px-6 py-3 text-gray-500">{doc.source}</td>
                  <td className="px-6 py-3">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${statusColor[doc.status] || "bg-gray-100"}`}>
                      {doc.status}
                    </span>
                  </td>
                  <td className="px-6 py-3 text-right">
                    <button
                      onClick={() => handleDelete(doc.id)}
                      className="text-xs text-red-500 hover:text-red-700 transition-colors"
                    >
                      Delete
                    </button>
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
