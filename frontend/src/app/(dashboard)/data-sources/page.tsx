"use client";

import { useState } from "react";
import { useDataSources } from "@/hooks/useDataSources";
import { DataSourceTable } from "@/components/DataSources/DataSourceTable";
import { UploadModal } from "@/components/DataSources/UploadModal";

export default function DataSourcesPage() {
  const {
    dataSources,
    isLoading,
    error,
    syncDataSource,
    deleteDataSource,
    refetch,
  } = useDataSources();

  const [isUploadOpen, setIsUploadOpen] = useState(false);

  return (
    <>
      {/* ── Page Header ──────────────────────────────────── */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
            Fuentes de datos
          </h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
            Gestiona los archivos y conexiones que alimentan a tu agente de IA.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {/* Google Drive button (placeholder for future) */}
          <button
            disabled
            title="Próximamente"
            className="px-4 py-2.5 text-sm font-medium rounded-lg border border-zinc-300 dark:border-zinc-600 text-zinc-400 dark:text-zinc-500 cursor-not-allowed flex items-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" d="M13.19 8.688a4.5 4.5 0 011.242 7.244l-4.5 4.5a4.5 4.5 0 01-6.364-6.364l1.757-1.757m13.35-.622l1.757-1.757a4.5 4.5 0 00-6.364-6.364l-4.5 4.5a4.5 4.5 0 001.242 7.244" />
            </svg>
            Conectar Drive
          </button>

          {/* Upload Excel button */}
          <button
            onClick={() => setIsUploadOpen(true)}
            className="px-4 py-2.5 text-sm font-medium rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 active:bg-indigo-800 transition-colors flex items-center gap-2 shadow-sm"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
            </svg>
            Subir Excel
          </button>
        </div>
      </div>

      {/* ── Content ──────────────────────────────────────── */}
      {isLoading ? (
        <div className="flex items-center justify-center py-20">
          <div className="flex flex-col items-center gap-3">
            <svg
              className="w-8 h-8 text-indigo-600 animate-spin"
              fill="none"
              viewBox="0 0 24 24"
            >
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            <span className="text-sm text-zinc-500">Cargando fuentes de datos...</span>
          </div>
        </div>
      ) : error ? (
        <div className="rounded-xl border border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-950/30 p-6 text-center">
          <p className="text-sm text-red-700 dark:text-red-400 mb-3">
            {error}
          </p>
          <button
            onClick={refetch}
            className="text-sm font-medium text-indigo-600 hover:text-indigo-700 transition-colors"
          >
            Reintentar
          </button>
        </div>
      ) : (
        <DataSourceTable
          dataSources={dataSources}
          onSync={syncDataSource}
          onDelete={deleteDataSource}
        />
      )}

      {/* ── Upload Modal ─────────────────────────────────── */}
      <UploadModal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
      />
    </>
  );
}
