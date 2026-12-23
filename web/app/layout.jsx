import { Source_Sans_3 } from "next/font/google";
import Menu from "./menu";
import "./style.css";

const font = Source_Sans_3({ subsets: ["latin"], variable: "--font" });

export const metadata = {
  title: "Photo Restoration",
  description: "Upload an old photo and get it back without the scratches, dust and faded colour.",
  icons: { icon: "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🖼️</text></svg>" },
};

export default function Layout({ children }) {
  return (
    <html lang="en" className={font.variable}>
      <body>
        <Menu />
        <main>{children}</main>
      </body>
    </html>
  );
}
