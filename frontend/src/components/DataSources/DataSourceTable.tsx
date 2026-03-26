import type { DataSource } from "@/types/api";
import { StatusBadge } from "./StatusBadge";
import { formatRelativeTime } from "@/lib/utils";

// ── Props ──────────────────────────────────────────────────────

interface DataSourceTableProps {
  dataSources: DataSource[];
  onSync: (id: string) => void;
  onDelete: (id: string) => void;
}

// ── Component (Server-compatible, no "use client" needed) ─────

export function DataSourceTable({
  dataSources,
  onSync,
  onDelete,
}: DataSourceTableProps) {
  if (dataSources.length === 0) {
    return (
      <div className="text-center py-16">
        <div className="w-16 h-16 mx-auto rounded-full bg-zinc-100 dark:bg-zinc-800 flex items-center justify-center mb-4">
          <svg className="w-8 h-8 text-zinc-400" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" d="M20.25 6.375c0 2.278-3.694 4.125-8.25 4.125S3.75 8.653 3.75 6.375m16.5 0c0-2.278-3.694-4.125-8.25-4.125S3.75 4.097 3.75 6.375m16.5 0v11.25c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125V6.375m16.5 0v3.75m-16.5-3.75v3.75m16.5 0v3.75C20.25 16.153 16.556 18 12 18s-8.25-1.847-8.25-4.125v-3.75m16.5 0c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125" />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-zinc-900 dark:text-white">
          Sin fuentes de datos
        </h3>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1 max-w-sm mx-auto">
          Sube un archivo Excel o conecta Google Drive para que tu agente pueda
          responder con datos reales.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-zinc-200 dark:border-zinc-700">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-zinc-50 dark:bg-zinc-800/60 text-left text-zinc-500 dark:text-zinc-400">
            <th className="px-4 py-3 font-medium">Nombre</th>
            <th className="px-4 py-3 font-medium">Tipo</th>
            <th className="px-4 py-3 font-medium">Estado</th>
            <th className="px-4 py-3 font-medium">Filas</th>
            <th className="px-4 py-3 font-medium">Última sincronización</th>
            <th className="px-4 py-3 font-medium text-right">Acciones</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800">
          {dataSources.map((ds) => (
            <tr
              key={ds.id}
              className="hover:bg-zinc-50 dark:hover:bg-zinc-800/40 transition-colors"
            >
              <td className="px-4 py-3 font-medium text-zinc-900 dark:text-white">
                {ds.name}
              </td>
              <td className="px-4 py-3 text-zinc-600 dark:text-zinc-400">
                <TypeLabel type={ds.type} />
              </td>
              <td className="px-4 py-3">
                <StatusBadge status={ds.status} />
              </td>
              <td className="px-4 py-3 text-zinc-600 dark:text-zinc-400 tabular-nums">
                {ds.total_rows?.toLocaleString() ?? "—"}
              </td>
              <td className="px-4 py-3 text-zinc-500 dark:text-zinc-400">
                {ds.last_synced_at
                  ? formatRelativeTime(ds.last_synced_at)
                  : "Nunca"}
              </td>
              <td className="px-4 py-3 text-right">
                <div className="flex items-center justify-end gap-1">
                  <button
                    onClick={() => onSync(ds.id)}
                    title="Re-sincronizar"
                    className="p-1.5 rounded-md text-zinc-400 hover:text-indigo-600 hover:bg-indigo-50 dark:hover:bg-indigo-950/30 transition-colors"
                  >
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182" />
                    </svg>
                  </button>
                  <button
                    onClick={() => onDelete(ds.id)}
                    title="Eliminar"
                    className="p-1.5 rounded-md text-zinc-400 hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors"
                  >
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" />
                    </svg>
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ── Helpers ────────────────────────────────────────────────────

function TypeLabel({ type }: { type: DataSource["type"] }) {
  const labels: Record<DataSource["type"], { label: string; icon: string }> = {
    excel: { label: "Excel", icon: "📊" },
    google_sheet: { label: "Google Sheet", icon: "📗" },
    google_drive: { label: "Google Drive", icon: "☁️" },
  };
  const { label, icon } = labels[type];
  return (
    <span className="inline-flex items-center gap-1.5">
      <span>{icon}</span>
      <span>{label}</span>
    </span>
  );
}
