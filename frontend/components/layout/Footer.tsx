export function Footer() {
  return (
    <footer
      className="mt-auto"
      style={{ borderTop: "1px solid var(--color-border-subtle)" }}
    >
      <div
        className="page-container flex items-center justify-between py-4 text-xs"
        style={{ color: "var(--color-text-muted)" }}
      >
        <span>InboxPilot — Email deliverability diagnostics</span>
        <span>
          Built with{" "}
          <a
            href="https://nextjs.org"
            className="underline underline-offset-2"
            style={{ color: "var(--color-text-muted)" }}
            target="_blank"
            rel="noopener noreferrer"
          >
            Next.js
          </a>
        </span>
      </div>
    </footer>
  );
}
