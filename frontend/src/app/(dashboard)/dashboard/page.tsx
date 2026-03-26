export default function DashboardPage() {
  return (
    <>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
          Dashboard
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
          Resumen general de tu negocio y estado del agente.
        </p>
      </div>

      {/* Metric cards placeholder */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {[
          { label: "Conversaciones activas", value: "—", icon: "💬" },
          { label: "Contactos totales", value: "—", icon: "👥" },
          { label: "Mensajes hoy", value: "—", icon: "📨" },
          { label: "Estado del agente", value: "Activo", icon: "🤖" },
        ].map((metric) => (
          <div
            key={metric.label}
            className="bg-white dark:bg-zinc-900 rounded-xl border border-zinc-200 dark:border-zinc-800 p-5 hover:shadow-md transition-shadow"
          >
            <div className="flex items-center justify-between mb-3">
              <span className="text-2xl">{metric.icon}</span>
            </div>
            <p className="text-2xl font-bold text-zinc-900 dark:text-white">
              {metric.value}
            </p>
            <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
              {metric.label}
            </p>
          </div>
        ))}
      </div>
    </>
  );
}
