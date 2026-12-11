import type { Metadata } from "next";
import { IBM_Plex_Mono, IBM_Plex_Sans } from "next/font/google";
import Link from "next/link";

import { site } from "@/shared/config/site";
import { Container, ExternalLink } from "@/shared/ui";
import { SiteNav } from "@/shared/ui/SiteNav";

import "./globals.css";

const sans = IBM_Plex_Sans({
  variable: "--font-sans-face",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
});
const mono = IBM_Plex_Mono({ variable: "--font-mono-face", subsets: ["latin"], weight: ["400"] });

export const metadata: Metadata = {
  title: { default: site.name, template: `%s · ${site.shortName}` },
  description: site.description,
  openGraph: { title: site.name, description: site.description, locale: "es_PE", type: "website" },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className={`${sans.variable} ${mono.variable} antialiased`}>
      <body className="flex min-h-dvh flex-col bg-bg font-sans text-fg">
        <a
          href="#contenido"
          className="sr-only z-50 rounded bg-accent px-3 py-2 text-accent-fg focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
        >
          Saltar al contenido
        </a>
        <header className="border-b border-line bg-surface">
          <Container className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between">
            <Link href="/" className="font-semibold tracking-tight">
              {site.name}
            </Link>
            <SiteNav />
          </Container>
        </header>
        <main id="contenido" className="flex-1 py-10">
          <Container>{children}</Container>
        </main>
        <footer className="border-t border-line bg-surface py-6 text-sm text-muted">
          <Container className="flex flex-col gap-2 sm:flex-row sm:justify-between">
            <p>
              Hecho por <ExternalLink href={site.portfolioUrl}>{site.author}</ExternalLink>
              {site.repoPublic && (
                <>
                  {" "}
                  · código en <ExternalLink href={site.repoUrl}>GitHub</ExternalLink>
                </>
              )}
            </p>
            <p>Información referencial basada en normas públicas; verifica el texto oficial vigente.</p>
          </Container>
        </footer>
      </body>
    </html>
  );
}
