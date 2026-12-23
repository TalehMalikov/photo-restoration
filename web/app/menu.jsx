"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [["/", "🏠", "Home"], ["/restore", "🖼️", "Restore"], ["/design", "🗺️", "System design"]];

export default function Menu() {
  const path = usePathname();
  return (
    <nav className="menu">
      {PAGES.map(([href, icon, title]) => (
        <Link key={href} href={href} aria-current={path === href ? "page" : undefined}><span>{icon}</span>{title}</Link>
      ))}
      <a href="https://github.com/TalehMalikov/photo-restoration"><span>💻</span>Code</a>
    </nav>
  );
}
