"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { nav } from "@/shared/config/site";

function isActive(pathname: string, href: string) {
  return href === "/" ? pathname === "/" : pathname.startsWith(href.replace(/\/$/, ""));
}

/** Main navigation. Client only to mark the current page (aria-current). */
export function SiteNav() {
  const pathname = usePathname();
  return (
    <nav aria-label="Principal">
      <ul className="flex flex-wrap gap-x-1 gap-y-1 text-sm">
        {nav.map((item) => {
          const active = isActive(pathname, item.href);
          return (
            <li key={item.href}>
              <Link
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={
                  active
                    ? "rounded px-2 py-1 font-medium text-fg underline decoration-accent decoration-2 underline-offset-4"
                    : "rounded px-2 py-1 text-muted hover:text-fg"
                }
              >
                {item.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
