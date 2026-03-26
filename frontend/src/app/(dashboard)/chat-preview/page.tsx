export default function ChatPreviewPage() {
  return (
    <>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
          Chat Preview
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
          Prueba tu agente en un simulador antes de activarlo en WhatsApp.
        </p>
      </div>
      <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-12 text-center">
        <span className="text-4xl mb-4 block">🧪</span>
        <h3 className="text-lg font-medium text-zinc-900 dark:text-white">
          Próximamente
        </h3>
        <p className="text-sm text-zinc-500 max-w-md mx-auto mt-2">
          Simula conversaciones directamente desde el dashboard para verificar
          las respuestas de tu agente sin enviar mensajes por WhatsApp.
        </p>
      </div>
    </>
  );
}
