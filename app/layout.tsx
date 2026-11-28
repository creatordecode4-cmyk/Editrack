import "./globals.css";

export const viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#e9ecf3" },
    { media: "(prefers-color-scheme: dark)", color: "#07080c" },
  ],
};

export const metadata = { title: "MotionCut", description: "AI video editor for SaaS motion graphics" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
