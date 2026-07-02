"use client";

import React, { useState, useEffect, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { apiRequest } from "@/lib/api/client";
import { Fingerprint } from "lucide-react";

function VerifyOtpForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const phoneParam = searchParams.get("phone") || "";

  const [phone, setPhone] = useState(phoneParam);
  const [otp, setOtp] = useState("");
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    if (phoneParam) {
      setPhone(phoneParam);
    }
  }, [phoneParam]);

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setMsg(null);

    const response = await apiRequest("/auth/verify-otp/", {
      method: "POST",
      body: JSON.stringify({ phone, otp }),
    });

    setLoading(false);

    if (response?.status === "success") {
      setMsg("Phone verification complete! Redirecting to login workspace...");
      setTimeout(() => {
        router.push("/login");
      }, 2000);
    } else {
      setMsg(`Verification failed: ${response?.message || "Invalid OTP code."}`);
    }
  };

  return (
    <div className="w-full max-w-md space-y-8 bg-white p-8 rounded-xl border border-slate-200 shadow-sm">
      <div className="text-center">
        <h2 className="text-3xl font-black text-slate-900">Verify Identity</h2>
        <p className="mt-2 text-sm text-slate-500">Enter the 6-digit code sent to your phone</p>
      </div>

      {msg && (
        <div className="p-3 bg-blue-50 border border-blue-100 text-blue-800 text-xs rounded-md">
          {msg}
        </div>
      )}

      <form className="mt-8 space-y-6" onSubmit={handleVerify}>
        <div className="space-y-4 rounded-md">
          {/* Phone Field */}
          <div>
            <label className="text-xs font-bold text-slate-500 uppercase tracking-wider block mb-1">Registered Phone</label>
            <input
              type="tel"
              required
              disabled={!!phoneParam}
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-slate-50 focus:outline-none"
            />
          </div>

          {/* OTP Field */}
          <div>
            <label className="text-xs font-bold text-slate-500 uppercase tracking-wider block mb-1">Verification Code</label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-slate-400">
                <Fingerprint className="h-4 w-4" />
              </span>
              <input
                type="text"
                required
                maxLength={6}
                placeholder="000000"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                className="w-full pl-10 pr-3 py-2 border border-slate-300 rounded-lg text-sm tracking-widest font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full py-3 px-4 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded-lg transition duration-200 text-sm"
        >
          {loading ? "Verifying..." : "Confirm Verification Code"}
        </button>
      </form>
    </div>
  );
}

export default function VerifyOtpPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12 sm:px-6 lg:px-8">
      <Suspense fallback={
        <div className="text-sm text-slate-500">Loading components...</div>
      }>
        <VerifyOtpForm />
      </Suspense>
    </div>
  );
}