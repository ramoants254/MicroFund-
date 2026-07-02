"use client";

import React from "react";
import { Clock, Check } from "lucide-react";
import type { Group } from "./types";

interface IncomingInvitationsProps {
  pendingInvites: Group[];
  onAcceptInvite: (groupId: string) => void;
}

export default function IncomingInvitations({
  pendingInvites,
  onAcceptInvite,
}: IncomingInvitationsProps) {
  if (pendingInvites.length === 0) return null;

  return (
    <div className="space-y-3">
      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1">
        <Clock className="h-4 w-4 text-amber-500" />
        Incoming Invitations
      </h4>
      {pendingInvites.map((invite) => (
        <div
          key={invite.id}
          className="p-4 bg-amber-50 rounded-xl border border-amber-100 flex items-center justify-between"
        >
          <span className="text-sm font-bold text-amber-900">{invite.name}</span>
          <button
            onClick={() => onAcceptInvite(invite.id)}
            className="p-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg transition"
          >
            <Check className="h-4 w-4" />
          </button>
        </div>
      ))}
    </div>
  );
}
