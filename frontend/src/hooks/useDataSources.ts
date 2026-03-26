"use client";

import { useCallback, useEffect, useState } from "react";
import { api, ApiClientError } from "@/lib/api";
import type { DataSource, DataSourceUploadResponse } from "@/types/api";

// ── State shape ────────────────────────────────────────────────

interface DataSourcesState {
  /** List of all data sources for the current business */
  dataSources: DataSource[];
  /** True while the initial list is loading */
  isLoading: boolean;
  /** Error from the last list fetch, if any */
  error: string | null;
}

interface UploadState {
  /** True while the file is being uploaded & processed */
  isUploading: boolean;
  /** Upload progress percentage (0-100). Synthetic for now. */
  progress: number;
  /** Error from the last upload attempt */
  uploadError: string | null;
  /** The newly created data source after a successful upload */
  uploadedSource: DataSourceUploadResponse | null;
}

// ── Hook: useDataSources ───────────────────────────────────────

export function useDataSources() {
  const [state, setState] = useState<DataSourcesState>({
    dataSources: [],
    isLoading: true,
    error: null,
  });

  const [upload, setUpload] = useState<UploadState>({
    isUploading: false,
    progress: 0,
    uploadError: null,
    uploadedSource: null,
  });

  // ── Fetch all data sources ─────────────────────────────────

  const fetchDataSources = useCallback(async () => {
    setState((prev) => ({ ...prev, isLoading: true, error: null }));
    try {
      const data = await api.get<DataSource[]>("/api/data-sources");
      setState({ dataSources: data, isLoading: false, error: null });
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message
          : "Error al cargar las fuentes de datos";
      setState((prev) => ({ ...prev, isLoading: false, error: message }));
    }
  }, []);

  // ── Upload Excel file ──────────────────────────────────────

  const uploadExcel = useCallback(
    async (file: File, name?: string) => {
      // Reset upload state
      setUpload({
        isUploading: true,
        progress: 0,
        uploadError: null,
        uploadedSource: null,
      });

      // Validate client-side before sending
      const ALLOWED_TYPES = [
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel",
      ];
      const MAX_SIZE_MB = 10;

      if (!ALLOWED_TYPES.includes(file.type)) {
        setUpload((prev) => ({
          ...prev,
          isUploading: false,
          uploadError:
            "Formato no soportado. Solo se aceptan archivos Excel (.xlsx, .xls).",
        }));
        return;
      }

      if (file.size > MAX_SIZE_MB * 1024 * 1024) {
        setUpload((prev) => ({
          ...prev,
          isUploading: false,
          uploadError: `El archivo excede el límite de ${MAX_SIZE_MB} MB.`,
        }));
        return;
      }

      // Simulate progress (real progress would need XHR/streams)
      const progressInterval = setInterval(() => {
        setUpload((prev) => ({
          ...prev,
          progress: Math.min(prev.progress + 10, 90),
        }));
      }, 300);

      try {
        const formData = new FormData();
        formData.append("file", file);
        if (name) {
          formData.append("name", name);
        }

        const result = await api.upload<DataSourceUploadResponse>(
          "/api/data-sources/upload",
          formData
        );

        clearInterval(progressInterval);
        setUpload({
          isUploading: false,
          progress: 100,
          uploadError: null,
          uploadedSource: result,
        });

        // Refresh the list to include the new source
        await fetchDataSources();
      } catch (err) {
        clearInterval(progressInterval);
        const message =
          err instanceof ApiClientError
            ? err.message
            : "Error al subir el archivo. Intenta de nuevo.";
        setUpload({
          isUploading: false,
          progress: 0,
          uploadError: message,
          uploadedSource: null,
        });
      }
    },
    [fetchDataSources]
  );

  // ── Delete a data source ───────────────────────────────────

  const deleteDataSource = useCallback(
    async (id: string) => {
      try {
        await api.delete(`/api/data-sources/${id}`);
        await fetchDataSources();
      } catch (err) {
        const message =
          err instanceof ApiClientError
            ? err.message
            : "Error al eliminar la fuente de datos";
        setState((prev) => ({ ...prev, error: message }));
      }
    },
    [fetchDataSources]
  );

  // ── Sync a data source ─────────────────────────────────────

  const syncDataSource = useCallback(
    async (id: string) => {
      try {
        await api.post(`/api/data-sources/${id}/sync`);
        await fetchDataSources();
      } catch (err) {
        const message =
          err instanceof ApiClientError
            ? err.message
            : "Error al sincronizar la fuente de datos";
        setState((prev) => ({ ...prev, error: message }));
      }
    },
    [fetchDataSources]
  );

  // ── Reset upload state (for closing modal) ─────────────────

  const resetUpload = useCallback(() => {
    setUpload({
      isUploading: false,
      progress: 0,
      uploadError: null,
      uploadedSource: null,
    });
  }, []);

  // ── Initial fetch ──────────────────────────────────────────

  useEffect(() => {
    fetchDataSources();
  }, [fetchDataSources]);

  return {
    // List state
    ...state,
    refetch: fetchDataSources,

    // Upload state & actions
    ...upload,
    uploadExcel,
    resetUpload,

    // CRUD actions
    deleteDataSource,
    syncDataSource,
  };
}
