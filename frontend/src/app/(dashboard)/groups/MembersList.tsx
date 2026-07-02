"use client";

import React from "react";
import { Users, UserPlus } from "lucide-react";
import type { GroupMember } from "./types";

interface MembersListProps {
  members: GroupMember[];
  invitePhone: string;
  setInvitePhone: (phone: string) => void;
  onInviteSubmit: (e: React.FormEvent) => void;
  actionMsg: string | null;
}

export default function MembersList({
  members,
  invitePhone,
  setInvitePhone,
  onInviteSubmit,
  actionMsg,
}: MembersListProps) {
  return (
    <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-slate-100 pb-4">
        <h3 className="text-lg font-bold text-slate-800 flex items-center gap-2">
          <Users className="h-5 w-5 text-blue-600" />
          Enrolled Circle Members
        </h3>

        <form onSubmit={onInviteSubmit} className="flex gap-2">
          <input
            type="tel"
            required
            placeholder="Invitee Phone"
            value={invitePhone}
            onChange={(e) => setInvitePhone(e.target.value)}
            className="p-2 border border-slate-200 rounded-lg text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            className="px-3 py-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-lg inline-flex items-center gap-1"
          >
            <UserPlus className="h-3.5 w-3.5" />
            Invite
          </button>
        </form>
      </div>

      {actionMsg && (
        <p className="text-xs text-blue-700 bg-blue-50 p-2 rounded-lg">{actionMsg}</p>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {members?.map((m) => (
          <div
            key={m.id}
            className="p-4 bg-slate-50 border border-slate-100 rounded-xl flex justify-between items-center"
          >
            <div>
              <p className="font-bold text-slate-800 text-sm">{m.phone}</p>
              <p className="text-xs text-slate-400 capitalize font-semibold mt-0.5">
                {m.role}
              </p>
            </div>
            <span
              className={`px-2 py-0.5 text-xs font-bold rounded-full capitalize ${
                m.status === "active"
                  ? "bg-emerald-50 text-emerald-700 border border-emerald-100"
                  : "bg-amber-50 text-amber-700 border border-amber-100"
              }`}
            >
              {m.status}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
