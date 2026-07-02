"use client";

import React from "react";
import Link from "next/link";
import { useSession, signOut } from "next-auth/react";

export default function Navbar() {
  const { data: session } = useSession();

  return (
    <nav className="bg-white border-b border-slate-200 shadow-sm sticky top-0 z-40">
      <div className="mx-auto max-w-7xl px-4">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center gap-8">
            <Link href="/" className="text-xl font-bold text-blue-700">
              MicroFund
            </Link>

            {session && (
              <div className="hidden md:flex items-center gap-4">
                <Link
                  href="/groups"
                  className="text-sm font-semibold text-slate-600 hover:text-blue-700 transition"
                >
                  Groups
                </Link>
                <Link
                  href="/loans"
                  className="text-sm font-semibold text-slate-600 hover:text-blue-700 transition"
                >
                  Loans
                </Link>
                <Link
                  href="/calculator"
                  className="text-sm font-semibold text-slate-600 hover:text-blue-700 transition"
                >
                  Calculator
                </Link>
              </div>
            )}
          </div>

          <div className="flex items-center gap-4">
            {session ? (
              <button
                onClick={() => signOut()}
                className="text-sm font-semibold text-slate-600 hover:text-red-600 transition"
              >
                Sign Out
              </button>
            ) : (
              <div className="flex items-center gap-4">
                <Link
                  href="/login"
                  className="text-sm font-semibold text-slate-600 hover:text-blue-700 transition"
                >
                  Login
                </Link>
                <Link
                  href="/register"
                  className="text-sm font-semibold bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition"
                >
                  Register
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}
