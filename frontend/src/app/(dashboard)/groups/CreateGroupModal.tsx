"use client";

import React from "react";
import { X } from "lucide-react";

interface CreateGroupModalProps {
  isOpen: boolean;
  onClose: () => void;
  newGroupName: string;
  setNewGroupName: (name: string) => void;
  onSubmit: (e: React.FormEvent) => void;
  isPending: boolean;
}

export default function CreateGroupModal({
  isOpen,
  onClose,
  newGroupName,
  setNewGroupName,
  onSubmit,
  isPending,
}: CreateGroupModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm px-4">
      <form
        onSubmit={onSubmit}
        className="relative w-full max-w-md bg-white rounded-2xl border border-slate-100 shadow-2xl p-6 space-y-6"
      >
        <div className="flex justify-between items-center">
          <h3 className="text-lg font-black text-slate-900">
            Establish Lending Circle
          </h3>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded-lg hover:bg-slate-100 text-slate-400"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-2">
          <label className="text-xs font-bold text-slate-400 uppercase tracking-wider">
            Group Name
          </label>
          <input
            type="text"
            required
            placeholder="e.g. Furaha Women Chama"
            value={newGroupName}
            onChange={(e) => setNewGroupName(e.target.value)}
            className="w-full p-3 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <button
          type="submit"
          disabled={isPending}
          className="w-full py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-300 text-white text-sm font-bold rounded-xl shadow-md transition"
        >
          {isPending ? "Creating Circle..." : "Create Mutual Circle"}
        </button>
      </form>
    </div>
  );
}
