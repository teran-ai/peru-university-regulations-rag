import type { Metadata, Viewport } from "next";
import { Archivo, Fraunces, IBM_Plex_Mono } from "next/font/google";
import Link from "next/link";

import { site } from "@/shared/config/site";
import { Container, ExternalLink } from "@/shared/ui";
import { BrandMark } from "@/shared/ui/BrandMark";
import { SiteNav } from "@/shared/ui/SiteNav";
import { THEME_INIT_SCRIPT, ThemeToggle } from "@/shared/ui/ThemeToggle";

import "./globals.css";

// Display: Fraunces (variable, optical sizes) gives titles the weight of a legal text without feeling old.
// Reading: Archivo, the TERÁN brand's text face. Data and citations: IBM Plex Mono.
const display = Fraunces({
  variable: "--font-display-face",
  subsets: ["latin"],
  axes: ["opsz"],
  display: "swap",
});
const sans = Archivo({ variable: "--font-sans-face", subsets: ["latin"], display: "swap" });
const mono = IBM_Plex_Mono({ variable: "--font-mono-face", subsets: ["latin"], weight: ["400", "500"] });

export const metadata: Metadata = {
  title: { default: site.name, template: `%s · ${site.shortName}` },
  description: site.description,
  openGraph: { title: site.name, description: site.description, locale: "es_PE", type: "website" },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#f6f3ec" },
    { media: "(prefers-color-scheme: dark)", color: "#0b1624" },
  ],
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="es"
      className={`${display.variable} ${sans.variable} ${mono.variable} antialiased`}
      // the inline script may set data-theme before React hydrates
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="flex min-h-dvh flex-col bg-bg font-sans text-fg">
        <a
          href="#contenido"
          className="sr-only z-50 rounded bg-accent px-3 py-2 text-accent-fg focus:not-sr-only focus:fixed focus:top-2 focus:left-2"
        >
          Saltar al contenido
        </a>
        <header className="sticky top-0 z-40 border-b border-line/70 bg-bg/80 backdrop-blur-md">
          <Container className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-3">
            <Link href="/" className="group flex items-center gap-2.5">
              <BrandMark className="size-7 text-fg transition-transform duration-500 group-hover:rotate-90" />
              <span className="leading-tight">
                <span className="block text-sm font-semibold tracking-tight">{site.shortName}</span>
                <span className="eyebrow block text-[0.625rem]">por TERÁN</span>
              </span>
            </Link>
            <div className="order-3 -mx-2 w-full overflow-x-auto [scrollbar-width:none] sm:order-2 sm:mx-0 sm:w-auto">
              <SiteNav />
            </div>
            <div className="order-2 sm:order-3">
              <ThemeToggle />
            </div>
          </Container>
        </header>
        <main id="contenido" className="flex-1 pb-24">
          {children}
        </main>
        <footer className="border-t border-line bg-sunken/60">
          <div className="andean-band opacity-80" aria-hidden="true" />
          <Container className="grid gap-6 py-10 text-sm sm:grid-cols-[1fr_auto] sm:items-end">
            <div>
              <p className="display text-2xl">
                TERÁN<span className="text-accent">.</span>
              </p>
              <p className="eyebrow mt-1">Del diseño al deploy</p>
              <p className="mt-4 text-muted">
                Hecho por <ExternalLink href={site.portfolioUrl}>{site.author}</ExternalLink>
                {site.repoPublic && (
                  <>
                    {" "}
                    · código en <ExternalLink href={site.repoUrl}>GitHub</ExternalLink>
                  </>
                )}
              </p>
            </div>
            <p className="max-w-sm text-muted sm:text-right">
              Información referencial basada en normas públicas; verifica el texto oficial vigente.
            </p>
          </Container>
        </footer>
      </body>
    </html>
  );
}
