"use client";

import React from "react";
import { Vote, CheckCircle2 } from "lucide-react";
import type { GroupLoan } from "./types";

interface GroupLoansVotingSectionProps {
  groupLoans: GroupLoan[];
  isMounted: boolean;
  onVote: ({ loanId, decision }: { loanId: string; decision: "approve" | "reject" }) => void;
}

export default function GroupLoansVotingSection({
  groupLoans,
  isMounted,
  onVote,
}: GroupLoansVotingSectionProps) {
  return (
    <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm space-y-4">
      <div className="flex items-center gap-2 border-b border-slate-100 pb-4">
        <Vote className="h-5 w-5 text-blue-600" />
        <h3 className="text-lg font-bold text-slate-800">Mutual Circle Approvals</h3>
      </div>

      {groupLoans.length > 0 ? (
        <div className="space-y-4">
          {groupLoans.map((loan) => (
            <div
              key={loan.id}
              className="p-4 bg-slate-50 border border-slate-100 rounded-xl space-y-4"
            >
              <div className="flex justify-between items-start">
                <div>
                  <p className="font-bold text-slate-800 text-sm">
                    Allocation KES {Number(loan.total_amount).toLocaleString()}
                  </p>
                  <p className="text-xs text-slate-400 font-semibold mt-1">
                    Proposal submitted under mutual guarantee rules
                  </p>
                </div>
                <span className="px-2 py-0.5 bg-blue-50 text-blue-700 text-xs font-bold rounded-full border border-blue-100 capitalize">
                  {loan.status}
                </span>
              </div>

              {isMounted && (
                <div className="space-y-1">
                  <div className="flex justify-between text-[10px] text-slate-400 font-bold uppercase tracking-wider">
                    <span>Approval Level: {loan.votes_summary?.approval_rate_pct}%</span>
                    <span>
                      {loan.votes_summary?.approved_votes} of{" "}
                      {loan.votes_summary?.eligible_voters} votes cast
                    </span>
                  </div>
                  <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
                    <div
                      className="bg-emerald-500 h-2 rounded-full transition-all duration-300"
                      style={{ width: `${loan.votes_summary?.approval_rate_pct}%` }}
                    ></div>
                  </div>
                </div>
              )}

              {loan.status === "voting" && (
                <div className="flex justify-end gap-2">
                  <button
                    onClick={() => onVote({ loanId: loan.id, decision: "approve" })}
                    className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-lg transition"
                  >
                    Approve Request
                  </button>
                  <button
                    onClick={() => onVote({ loanId: loan.id, decision: "reject" })}
                    className="px-3 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 text-xs font-bold rounded-lg transition"
                  >
                    Decline Request
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="py-12 flex flex-col items-center justify-center text-slate-400 space-y-2">
          <CheckCircle2 className="h-8 w-8 text-slate-300" />
          <p className="text-xs">No active loan proposals require voting action.</p>
        </div>
      )}
    </div>
  );
}
