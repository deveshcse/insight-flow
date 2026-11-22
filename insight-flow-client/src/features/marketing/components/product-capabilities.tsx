const PRODUCT_CAPABILITIES = [
  {
    title: "CSV agent pipeline",
    description:
      "Discovery, planning, approval when needed, pandas sandbox, critic checks, and a synthesized answer.",
  },
  {
    title: "PDF Q&A",
    description:
      "Native PDFs answered with retrieval over your document—not a generic chat wrapper.",
  },
  {
    title: "Live agent visibility",
    description:
      "Watch steps and tool work stream into the chat as the run progresses.",
  },
  {
    title: "Charts & reports",
    description:
      "Chart specs in the thread; pin them to reports and export when you’re ready.",
  },
  {
    title: "Prep & quality",
    description:
      "Column review and empty-fill before analysis so agents start from cleaner frames.",
  },
  {
    title: "Your models",
    description:
      "Use server defaults or bring your own keys for Google, OpenAI, Anthropic, and more.",
  },
] as const

export function ProductCapabilities() {
  return (
    <section
      aria-labelledby="capabilities-heading"
      className="border-t border-border/60 bg-muted/30"
    >
      <div className="mx-auto w-full max-w-5xl px-4 py-14 sm:px-6">
        <h2
          id="capabilities-heading"
          className="text-sm font-medium tracking-wide text-muted-foreground uppercase"
        >
          What you get
        </h2>
        <ul className="mt-8 grid gap-8 sm:grid-cols-2 lg:grid-cols-3">
          {PRODUCT_CAPABILITIES.map((item) => (
            <li key={item.title} className="flex flex-col gap-2">
              <h3 className="text-base font-semibold tracking-tight">
                {item.title}
              </h3>
              <p className="text-sm leading-relaxed text-muted-foreground">
                {item.description}
              </p>
            </li>
          ))}
        </ul>
      </div>
    </section>
  )
}
