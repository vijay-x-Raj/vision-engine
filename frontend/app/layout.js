import "./globals.css";

export const metadata = {
  title: "Vision Engine",
  description: "Realtime vehicle and road-object detection",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
