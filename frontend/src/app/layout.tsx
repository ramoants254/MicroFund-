import React from 'react';
import Providers from '@/lib/providers';
import Navbar from '@/components/Navbar';
import './globals.css';

export const metadata = {
  title: 'MicroFund Control Room',
  description: 'Underwriter loan workspace console',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <Providers>
          <Navbar />
          {children}
        </Providers>
      </body>
    </html>
  );
}