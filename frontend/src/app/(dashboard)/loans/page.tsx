"use client";

import React, { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiRequest } from "@/lib/api/client";
import { 
  PlusCircle, 
  CreditCard, 
  Calendar, 
  Award, 
  CheckCircle, 
  AlertTriangle, 
  X, 
  ChevronRight, 
  DollarSign 
} from "lucide-react";

interface LoanProduct {
  id: number;
  name: string;
  min_amount: string;
  max_amount: string;
  interest_rate: string;
  max_term_months: number;
}

interface Loan {
  id: string;
  product_name: string;
  amount: string;
  status: string;
  interest_rate: string;
  repayments: any[];
}

export default function BorrowerDashboard() {
  const queryClient = useQueryClient();
  const [selectedLoan, setSelectedLoan] = useState<Loan | null>(null);
  
  // Modal & Application Form States
  const [isApplyOpen, setIsApplyOpen] = useState(false);
  const [selectedProductId, setSelectedProductId] = useState<number | "">("");
  const [applyAmount, setApplyAmount] = useState<number>(10000);
  const [applyTerm, setApplyTerm] = useState<number>(3);
  
  // Payment states
  const [repayAmount, setRepayAmount] = useState<string>("");
  const [repayStatusMsg, setRepayStatusMsg] = useState<string | null>(null);

  // ── Queries ──────────────────────────────────────────────────────────
  const { data: loans = [], refetch: refetchLoans } = useQuery<Loan[]>({
    queryKey: ["myLoans"],
    queryFn: () => apiRequest("/loans/applications/").then(res => {
      // If response has data field (wrapped), else return directly
      return res?.data || res || [];
    }),
  });

  const { data: products = [] } = useQuery<LoanProduct[]>({
    queryKey: ["loanProducts"],
    queryFn: () => apiRequest("/loans/products/").then(res => {
      // If response has data field (wrapped), else return directly
      return res?.data || res || [];
    }),
  });

  // Automatically select the first loan in list if none is chosen
  useEffect(() => {
    if (loans.length > 0 && !selectedLoan) {
      setSelectedLoan(loans[0]);
    }
  }, [loans, selectedLoan]);

  // Set default product when application modal is opened
  useEffect(() => {
    if (products.length > 0 && isApplyOpen && !selectedProductId) {
      setSelectedProductId(products[0].id);
    }
  }, [products, isApplyOpen, selectedProductId]);

  // Update form boundaries when active product shifts
  const activeProduct = products.find(p => p.id === selectedProductId);
  useEffect(() => {
    if (activeProduct) {
      setApplyAmount(Number(activeProduct.min_amount));
      setApplyTerm(Math.min(3, activeProduct.max_term_months));
    }
  }, [selectedProductId, activeProduct]);

  // ── Mutations ────────────────────────────────────────────────────────
  const applyMutation = useMutation({
    mutationFn: async () => {
      return apiRequest("/loans/applications/", {
        method: "POST",
        body: JSON.stringify({
          product: selectedProductId,
          amount: applyAmount,
          term_months: applyTerm,
        }),
      });
    },
    onSuccess: (res) => {
      if (res?.status !== "error") {
        setIsApplyOpen(false);
        queryClient.invalidateQueries({ queryKey: ["myLoans"] });
      }
    }
  });

  const repayMutation = useMutation({
    mutationFn: async () => {
      if (!selectedLoan) return;
      return apiRequest("/payments/initiate-repayment/", {
        method: "POST",
        body: JSON.stringify({
          loan_id: selectedLoan.id,
          amount: repayAmount
        })
      });
    },
    onSuccess: (res) => {
      setRepayLoading(false);
      if (res?.status === "success") {
        setRepayStatusMsg("Success! M-Pesa STK Push prompted. Enter your PIN to approve.");
        setRepayAmount("");
        queryClient.invalidateQueries({ queryKey: ["myLoans"] });
      } else {
        setRepayStatusMsg(`Failed: ${res?.message}`);
      }
    }
  });

  const [repayLoading, setRepayLoading] = useState(false);
  const handleRepaySubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setRepayLoading(true);
    setRepayStatusMsg(null);
    repayMutation.mutate();
  };

  // ── Local Reducing Balance Calculator for Live Preview ──────────────
  const getAmortizationPreview = (amount: number, annualRate: number, termMonths: number) => {
    const list = [];
    let remaining = amount;
    const monthlyPrincipal = Number((amount / termMonths).toFixed(2));
    const monthlyRate = (annualRate / 100) / 12;
    let currentDate = new Date();

    for (let i = 1; i <= termMonths; i++) {
      const interest = Number((remaining * monthlyRate).toFixed(2));
      const principal = i === termMonths ? remaining : monthlyPrincipal;
      const total = Number((principal + interest).toFixed(2));
      currentDate.setMonth(currentDate.getMonth() + 1);

      list.push({
        month: i,
        due_date: currentDate.toLocaleDateString(),
        principal,
        interest,
        total_due: total
      });
      remaining = Number((remaining - principal).toFixed(2));
    }
    return list;
  };

  const previewSchedule = activeProduct 
    ? getAmortizationPreview(applyAmount, Number(activeProduct.interest_rate), applyTerm)
    : [];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 space-y-8">
      {/* Upper header segment with action items */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-6">
        <div>
          <h1 className="text-3xl font-black text-slate-900 tracking-tight">👤 My Loan Workspace</h1>
          <p className="text-slate-500 text-sm mt-1">Request allocations, check payments, and track credit performance</p>
        </div>
        <div>
          <button
            onClick={() => setIsApplyOpen(true)}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold rounded-xl shadow-md transition"
          >
            <PlusCircle className="h-5 w-5" />
            Request New Loan
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Loan History sidebar navigation menu */}
        <div className="lg:col-span-1 space-y-4">
          <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider">My Loan History</h3>
          
          <div className="space-y-3">
            {loans.length > 0 ? (
              loans.map((loan) => (
                <div
                  key={loan.id}
                  onClick={() => setSelectedLoan(loan)}
                  className={`p-4 rounded-xl border cursor-pointer transition-all duration-200 shadow-sm ${
                    selectedLoan?.id === loan.id
                      ? "bg-blue-50 border-blue-300 ring-2 ring-blue-100"
                      : "bg-white border-slate-100 hover:bg-slate-50"
                  }`}
                >
                  <div className="flex justify-between items-center">
                    <span className="font-bold text-slate-800">{loan.product_name}</span>
                    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-bold capitalize ${
                      loan.status === 'active' || loan.status === 'disbursed'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-100'
                        : 'bg-amber-50 text-amber-700 border border-amber-100'
                    }`}>
                      {loan.status}
                    </span>
                  </div>
                  <div className="flex justify-between items-center text-xs text-slate-400 mt-3 font-semibold">
                    <span>Principal: KES {Number(loan.amount).toLocaleString()}</span>
                    <span className="flex items-center gap-1 text-blue-600">
                      Manage <ChevronRight className="h-3 w-3" />
                    </span>
                  </div>
                </div>
              ))
            ) : (
              <div className="p-8 bg-white border border-dashed border-slate-200 rounded-xl text-center space-y-3">
                <p className="text-sm text-slate-400">No loan records found on this account.</p>
                <button
                  onClick={() => setIsApplyOpen(true)}
                  className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-50 hover:bg-blue-100 text-blue-700 text-xs font-bold rounded-lg transition"
                >
                  <PlusCircle className="h-4 w-4" />
                  Apply for Loan
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Selected Loan Operations workspace portal */}
        <div className="lg:col-span-2 space-y-6">
          {selectedLoan ? (
            <>
              {/* Core numbers cards */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm flex items-center gap-4">
                  <div className="p-3 bg-blue-50 text-blue-600 rounded-lg">
                    <DollarSign className="h-6 w-6" />
                  </div>
                  <div>
                    <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Outstanding Balance</span>
                    <p className="text-2xl font-black text-slate-800 mt-1">
                      KES {selectedLoan.repayments?.reduce((acc, curr) => curr.status !== 'paid' ? acc + Number(curr.total_due) : acc, 0).toLocaleString()}
                    </p>
                  </div>
                </div>

                <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm flex items-center gap-4">
                  <div className="p-3 bg-emerald-50 text-emerald-600 rounded-lg">
                    <Calendar className="h-6 w-6" />
                  </div>
                  <div>
                    <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Next Payment Due</span>
                    <p className="text-2xl font-black text-emerald-600 mt-1">
                      KES {selectedLoan.repayments?.find(r => r.status !== 'paid')?.total_due ? Number(selectedLoan.repayments?.find(r => r.status !== 'paid')?.total_due).toLocaleString() : "0.00"}
                    </p>
                  </div>
                </div>
              </div>

              {/* Repayment STK trigger widget form */}
              <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm">
                <div className="flex items-center gap-2 border-b border-slate-100 pb-4 mb-4">
                  <CreditCard className="h-5 w-5 text-emerald-600" />
                  <h3 className="text-lg font-bold text-slate-800">Safaricom Lipa Na M-Pesa</h3>
                </div>

                <form onSubmit={handleRepaySubmit} className="flex gap-4">
                  <input
                    type="number"
                    required
                    min="10"
                    placeholder="Enter Payment Amount (KES)"
                    value={repayAmount}
                    onChange={(e) => setRepayAmount(e.target.value)}
                    className="flex-1 p-3 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                  <button
                    type="submit"
                    disabled={repayLoading}
                    className="px-6 py-3 bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-300 text-white font-bold rounded-lg transition duration-200 text-sm shadow-md"
                  >
                    {repayLoading ? "Promoting..." : "Pay via STK Push"}
                  </button>
                </form>

                {repayStatusMsg && (
                  <p className="text-xs text-blue-700 mt-4 bg-blue-50 p-3 rounded-lg border border-blue-100 flex items-center gap-1.5">
                    <Award className="h-4 w-4" />
                    {repayStatusMsg}
                  </p>
                )}
              </div>

              {/* Active amortization table view */}
              <div className="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
                <div className="px-6 py-5 border-b border-slate-100">
                  <h3 className="text-lg font-bold text-slate-800">Repayment Plan</h3>
                </div>

                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-slate-100 text-sm">
                    <thead className="bg-slate-50 text-slate-500 font-semibold uppercase tracking-wider text-xs">
                      <tr>
                        <th className="py-3 px-6 text-left">Due Date</th>
                        <th className="py-3 px-6 text-right">Scheduled Installment</th>
                        <th className="py-3 px-6 text-right">Paid Amount</th>
                        <th className="py-3 px-6 text-center">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 text-slate-700 font-medium">
                      {selectedLoan.repayments?.map((r, idx) => (
                        <tr key={idx} className="hover:bg-slate-50 transition-colors">
                          <td className="py-4 px-6 text-slate-500">{new Date(r.due_date).toLocaleDateString()}</td>
                          <td className="py-4 px-6 text-right text-slate-800 font-bold">KES {Number(r.total_due).toLocaleString()}</td>
                          <td className="py-4 px-6 text-right text-emerald-600">KES {Number(r.paid_amount).toLocaleString()}</td>
                          <td className="py-4 px-6 text-center">
                            <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-bold capitalize ${
                              r.status === 'paid'
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-100'
                                : r.status === 'overdue'
                                ? 'bg-rose-50 text-rose-700 border border-rose-100'
                                : 'bg-slate-100 text-slate-600 border border-slate-200'
                            }`}>
                              {r.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : (
            <div className="h-96 flex flex-col items-center justify-center bg-white rounded-xl border border-slate-200 border-dashed text-slate-400 space-y-2">
              <PlusCircle className="h-10 w-10 text-slate-300" />
              <p className="text-sm">Select or request a new loan allocation above to start.</p>
            </div>
          )}
        </div>
      </div>

      {/* ── LOAN APPLICATION MODAL ──────────────────────────────────────── */}
      {isApplyOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm px-4">
          <div className="relative w-full max-w-4xl bg-white rounded-2xl border border-slate-100 shadow-2xl overflow-hidden max-h-[90vh] flex flex-col">
            
            {/* Modal Header */}
            <div className="flex justify-between items-center px-6 py-4 border-b border-slate-100">
              <h3 className="text-xl font-black text-slate-900">Request Allocation Plan</h3>
              <button
                onClick={() => setIsApplyOpen(false)}
                className="p-1 rounded-lg hover:bg-slate-100 text-slate-400 transition"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Modal Body with internal scrolling */}
            <div className="p-6 overflow-y-auto space-y-6 flex-1 grid grid-cols-1 md:grid-cols-2 gap-8">
              
              {/* Form parameters inputs */}
              <div className="space-y-6">
                <div>
                  <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-2">Loan Product Option</label>
                  <select
                    value={selectedProductId}
                    onChange={(e) => setSelectedProductId(Number(e.target.value))}
                    className="w-full p-3 border border-slate-200 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="">-- Choose Product Option --</option>
                    {products.map((p) => (
                      <option key={p.id} value={p.id}>{p.name} ({p.interest_rate}% p.a.)</option>
                    ))}
                  </select>
                </div>

                {activeProduct && (
                  <>
                    <div>
                      <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-2">
                        Desired Amount: <span className="text-blue-600 font-bold">KES {applyAmount.toLocaleString()}</span>
                      </label>
                      <input
                        type="range"
                        min={Number(activeProduct.min_amount)}
                        max={Number(activeProduct.max_amount)}
                        step="500"
                        value={applyAmount}
                        onChange={(e) => setApplyAmount(Number(e.target.value))}
                        className="w-full h-2 bg-slate-100 rounded-lg appearance-none cursor-pointer"
                      />
                      <div className="flex justify-between text-[10px] text-slate-400 mt-1.5 font-bold">
                        <span>Min: KES {Number(activeProduct.min_amount).toLocaleString()}</span>
                        <span>Max: KES {Number(activeProduct.max_amount).toLocaleString()}</span>
                      </div>
                    </div>

                    <div>
                      <label className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-2">
                        Installment Term: <span className="text-blue-600 font-bold">{applyTerm} Months</span>
                      </label>
                      <input
                        type="range"
                        min="1"
                        max={activeProduct.max_term_months}
                        step="1"
                        value={applyTerm}
                        onChange={(e) => setApplyTerm(Number(e.target.value))}
                        className="w-full h-2 bg-slate-100 rounded-lg appearance-none cursor-pointer"
                      />
                      <div className="flex justify-between text-[10px] text-slate-400 mt-1.5 font-bold">
                        <span>Min: 1 Month</span>
                        <span>Max: {activeProduct.max_term_months} Months</span>
                      </div>
                    </div>

                    {/* Business rules callouts */}
                    {applyAmount > 50000 && (
                      <div className="p-3 bg-amber-50 rounded-lg border border-amber-100 text-amber-800 text-xs flex items-center gap-2">
                        <AlertTriangle className="h-4 w-4 shrink-0" />
                        <p className="font-medium">Rule active: Loans exceeding KES 50,000 require 2 guarantor co-sign endorsements before review.</p>
                      </div>
                    )}
                  </>
                )}
              </div>

              {/* Live Preview Plan */}
              <div className="bg-slate-50 p-6 rounded-xl border border-slate-100 flex flex-col justify-between">
                <div>
                  <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Estimated Amortization Preview</h4>
                  {activeProduct && previewSchedule.length > 0 ? (
                    <div className="space-y-2 max-h-[220px] overflow-y-auto text-xs">
                      <table className="min-w-full text-left divide-y divide-slate-200">
                        <thead>
                          <tr className="text-slate-400 font-bold">
                            <th className="pb-2">Month</th>
                            <th className="pb-2">Due Date</th>
                            <th className="pb-2 text-right">Installment</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-200 text-slate-600 font-medium">
                          {previewSchedule.map((item, idx) => (
                            <tr key={idx}>
                              <td className="py-2">Month {item.month}</td>
                              <td className="py-2">{item.due_date}</td>
                              <td className="py-2 text-right font-bold text-blue-600">KES {item.total_due.toLocaleString()}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <p className="text-slate-400 text-sm py-12 text-center">Select product and options to generate estimate plan.</p>
                  )}
                </div>

                {activeProduct && (
                  <button
                    onClick={() => applyMutation.mutate()}
                    disabled={applyMutation.isPending}
                    className="w-full py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-300 text-white font-bold rounded-xl shadow-md transition text-sm mt-4"
                  >
                    {applyMutation.isPending ? "Submitting Application Plan..." : "Submit Underwriting Application"}
                  </button>
                )}
              </div>

            </div>
          </div>
        </div>
      )}
    </div>
  );
}