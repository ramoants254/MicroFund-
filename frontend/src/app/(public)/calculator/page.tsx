"use client";

import React, { useState, useEffect } from "react";
import { apiRequest } from "@/lib/api/client";

interface Product {
  id: number;
  name: string;
  min_amount: string;
  max_amount: string;
  interest_rate: string;
  max_term_months: number;
}

interface Installment {
  due_date: string;
  principal: string;
  interest: string;
  total_due: string;
}

export default function CalculatorPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [selectedProductId, setSelectedProductId] = useState<number | "">("");
  const [amount, setAmount] = useState<number>(10000);
  const [term, setTerm] = useState<number>(3);
  const [schedule, setSchedule] = useState<Installment[]>([]);
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    async function loadProducts() {
      const response = await apiRequest("/loans/products/");
      if (response?.status !== "error" && Array.isArray(response)) {
        setProducts(response);
        if (response.length > 0) setSelectedProductId(response[0].id);
      }
    }
    loadProducts();
  }, []);

  const handleSimulate = async () => {
    if (!selectedProductId) return;
    setLoading(true);
    const response = await apiRequest("/loans/calculator/", {
      method: "POST",
      body: JSON.stringify({
        product_id: selectedProductId,
        amount: amount,
        term_months: term,
      }),
    });
    setLoading(false);
    if (response?.status === "success") {
      setSchedule(response.data.amortization_table);
    }
  };

  const selectedProduct = products.find(p => p.id === selectedProductId);

  return (
    <div className="max-w-4xl mx-auto my-12 p-6 bg-white rounded-lg shadow-md border border-gray-100">
      <h1 className="text-3xl font-bold text-gray-900 mb-2 text-center">🏦 Loan Simulator</h1>
      <p className="text-gray-600 text-center mb-8">Calculate your estimated weekly/monthly installment structures</p>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {/* Input Parameters Controls */}
        <div className="space-y-6">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-2">Select Loan Option</label>
            <select
              value={selectedProductId}
              onChange={(e) => setSelectedProductId(Number(e.target.value))}
              className="w-full p-3 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">-- Choose Option --</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>{p.name} ({p.interest_rate}% p.a.)</option>
              ))}
            </select>
          </div>

          {selectedProduct && (
            <>
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">
                  Amount: <span className="text-blue-600 font-bold">KES {amount.toLocaleString()}</span>
                </label>
                <input
                  type="range"
                  min={Number(selectedProduct.min_amount)}
                  max={Number(selectedProduct.max_amount)}
                  step="500"
                  value={amount}
                  onChange={(e) => setAmount(Number(e.target.value))}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
                <div className="flex justify-between text-xs text-gray-500 mt-1">
                  <span>Min: KES {Number(selectedProduct.min_amount).toLocaleString()}</span>
                  <span>Max: KES {Number(selectedProduct.max_amount).toLocaleString()}</span>
                </div>
              </div>

              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">
                  Duration: <span className="text-blue-600 font-bold">{term} Months</span>
                </label>
                <input
                  type="range"
                  min="1"
                  max={selectedProduct.max_term_months}
                  step="1"
                  value={term}
                  onChange={(e) => setTerm(Number(e.target.value))}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
                <div className="flex justify-between text-xs text-gray-500 mt-1">
                  <span>Min: 1 Month</span>
                  <span>Max: {selectedProduct.max_term_months} Months</span>
                </div>
              </div>

              <button
                onClick={handleSimulate}
                disabled={loading}
                className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-md transition duration-200"
              >
                {loading ? "Simulating Amortization..." : "Calculate Plan"}
              </button>
            </>
          )}
        </div>

        {/* Dynamic Schedule View Panel */}
        <div className="bg-gray-50 p-6 rounded-lg border border-gray-100 flex flex-col justify-between">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Repayment Estimate Plan</h2>
          {schedule.length > 0 ? (
            <div className="overflow-x-auto space-y-2 max-h-[350px] overflow-y-auto pr-1">
              <table className="min-w-full divide-y divide-gray-200 text-sm">
                <thead>
                  <tr className="text-gray-500 font-semibold">
                    <th className="py-2 text-left">Due Date</th>
                    <th className="py-2 text-right">Principal</th>
                    <th className="py-2 text-right">Interest</th>
                    <th className="py-2 text-right">Total Due</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {schedule.map((item, index) => (
                    <tr key={index} className="text-gray-700">
                      <td className="py-2 text-left">{new Date(item.due_date).toLocaleDateString()}</td>
                      <td className="py-2 text-right">KES {Number(item.principal).toLocaleString()}</td>
                      <td className="py-2 text-right">KES {Number(item.interest).toLocaleString()}</td>
                      <td className="py-2 text-right font-semibold text-blue-600">KES {Number(item.total_due).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-center py-12 text-gray-400">
              Select your parameters and click calculate to preview your plan.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}