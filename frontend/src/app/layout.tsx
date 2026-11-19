import "./globals.css";
import { Sidebar } from "../components/Sidebar";
import { ThemeProvider } from "../components/ThemeProvider";

export const metadata = { title: "FinanceAI — Public Finance Knowledge", description: "Evidence-grounded multilingual RAG for public finance documentation", icons: { icon: "/logo.svg" } };

export default function Root({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>
        <ThemeProvider>
          <a className="skip" href="#main">Skip to main content</a>
          <Sidebar />
          <div className="main" id="main"><main>{children}</main></div>
        </ThemeProvider>
      </body>
    </html>
  );
}
