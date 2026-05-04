import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Ianderstanding",
  description: "Executive project assistant",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
