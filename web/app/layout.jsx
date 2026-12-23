import { Bricolage_Grotesque, Figtree } from "next/font/google";
import Menu from "./menu";
import "./style.css";

const heading = Bricolage_Grotesque({ subsets: ["latin"], variable: "--heading" });
const body = Figtree({ subsets: ["latin"], variable: "--body" });

export const metadata = {
  title: "Photo Restoration",
  description: "Upload an old photo and get it back without the scratches, dust and faded colour.",
  icons: { icon: "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><circle cx='16' cy='16' r='14' fill='%23FFCB3D'/><path d='M16 2a14 14 0 0 1 0 28z' fill='%230B6E5B'/></svg>" },
};

export default function Layout({ children }) {
  return (
    <html lang="en" className={`${heading.variable} ${body.variable}`}>
      <body>
        <Menu />
        <main>{children}</main>
      </body>
    </html>
  );
}
