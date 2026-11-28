import "./globals.css";

export const metadata = { title: "MotionCut", description: "AI video editor for SaaS motion graphics" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
