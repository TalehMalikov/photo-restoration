"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [["/", "Restore a photo"], ["/design", "System design"]];

export default function Menu() {
  const path = usePathname();
  return (
    <nav className="menu">
      {PAGES.map(([href, title]) => (
        <Link key={href} href={href} aria-current={path === href ? "page" : undefined}>{title}</Link>
      ))}
      <a href="https://github.com/TalehMalikov/photo-restoration">Code</a>
    </nav>
  );
}
