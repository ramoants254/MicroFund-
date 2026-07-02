"use client";

import React, { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { PlusCircle, Users, AlertTriangle } from "lucide-react";
import { apiRequest } from "@/lib/api/client";
import type { Group, GroupLoan } from "./types";
import CreateGroupModal from "./CreateGroupModal";
import IncomingInvitations from "./IncomingInvitations";
import MembersList from "./MembersList";
import GroupLoansVotingSection from "./GroupLoansVotingSection";

export default function GroupCenter() {
  const queryClient = useQueryClient();
  const { data: session } = useSession();
  const [selectedGroupId, setSelectedGroupId] = useState<string | null>(null);
  const [isMounted, setIsMounted] = useState(false);

  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [newGroupName, setNewGroupName] = useState("");
  const [invitePhone, setInvitePhone] = useState("");
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  useEffect(() => {
    setIsMounted(true);
  }, []);

  // ── Queries ──────────────────────────────────────────────────────────
  const { data: groups = [] } = useQuery<Group[]>({
    queryKey: ["lendingGroups"],
    queryFn: () =>
      apiRequest("/groups/").then((res) => {
        if (res && !res.status) return res;
        return [];
      }),
  });

  const selectedGroup = groups.find((g) => g.id === selectedGroupId) || null;

  const { data: groupLoans = [] } = useQuery<GroupLoan[]>({
    queryKey: ["groupLoans", selectedGroup?.id],
    queryFn: () => {
      if (!selectedGroup) return [];
      return apiRequest("/group-loans/").then((res) => {
        if (res && !res.status) {
          return res.filter((l: any) => l.group === selectedGroup.id);
        }
        return [];
      });
    },
    enabled: !!selectedGroup,
  });

  // Automatically select first circle if none active
  useEffect(() => {
    if (groups.length > 0 && !selectedGroupId) {
      setSelectedGroupId(groups[0].id);
    }
  }, [groups, selectedGroupId]);

  // ── Mutations ────────────────────────────────────────────────────────
  const createGroupMutation = useMutation({
    mutationFn: async (name: string) => {
      return apiRequest("/groups/", {
        method: "POST",
        body: JSON.stringify({ name }),
      });
    },
    onSuccess: (res) => {
      if (res?.status !== "error") {
        setNewGroupName("");
        setIsCreateOpen(false);
        queryClient.invalidateQueries({ queryKey: ["lendingGroups"] });
      } else {
        setActionMsg(`Group Creation Failed: ${res.message}`);
      }
    },
  });

  const inviteMutation = useMutation({
    mutationFn: async (phone: string) => {
      if (!selectedGroup) return;
      return apiRequest(`/groups/${selectedGroup.id}/invite/`, {
        method: "POST",
        body: JSON.stringify({ phone }),
      });
    },
    onSuccess: (res) => {
      if (res?.status === "success") {
        setInvitePhone("");
        setActionMsg("Invitation dispatched successfully!");
        queryClient.invalidateQueries({ queryKey: ["lendingGroups"] });
      } else {
        setActionMsg(`Error: ${res?.message}`);
      }
    },
  });

  const acceptInviteMutation = useMutation({
    mutationFn: async (groupId: string) => {
      return apiRequest(`/groups/${groupId}/accept-invite/`, {
        method: "POST",
      });
    },
    onSuccess: (res) => {
      if (res?.status === "success") {
        queryClient.invalidateQueries({ queryKey: ["lendingGroups"] });
      }
    },
  });

  const voteMutation = useMutation({
    mutationFn: async ({
      loanId,
      decision,
    }: {
      loanId: string;
      decision: "approve" | "reject";
    }) => {
      return apiRequest(`/group-loans/${loanId}/vote/`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["groupLoans"] });
    },
  });

  const handleCreateSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    createGroupMutation.mutate(newGroupName);
  };

  const handleInviteSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    inviteMutation.mutate(invitePhone);
  };

  // ── Updated Inbound Filters ───────────────────────────────────────
  const currentUserId = (session?.user as any)?.id;

  const activeGroups = groups.filter((g) =>
    g.members?.some((m) => String(m.user) === String(currentUserId) && m.status === "active")
  );

  const pendingInvites = groups.filter((g) =>
    g.members?.some((m) => String(m.user) === String(currentUserId) && m.status === "invited")
  );

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 space-y-8">
      {/* Upper header action navigation */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-6">
        <div>
          <h1 className="text-3xl font-black text-slate-900 tracking-tight">
            👥 Group Lending Center
          </h1>
          <p className="text-slate-500 text-sm mt-1">
            Form Grameen borrowing circles with mutual liability structures
          </p>
        </div>
        <div>
          <button
            onClick={() => setIsCreateOpen(true)}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold rounded-xl shadow-md transition"
          >
            <PlusCircle className="h-5 w-5" />
            Establish New Circle
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Navigation side menu panel lists */}
        <div className="lg:col-span-1 space-y-6">
          {/* Incoming Invitations */}
          <IncomingInvitations
            pendingInvites={pendingInvites}
            onAcceptInvite={(id) => acceptInviteMutation.mutate(id)}
          />

          {/* Active Groups lists */}
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-slate-400 uppercase tracking-wider">
              My Circles
            </h3>
            {groups.length > 0 ? (
              groups.map((g) => (
                <div
                  key={g.id}
                  onClick={() => setSelectedGroupId(g.id)}
                  className={`p-4 rounded-xl border cursor-pointer transition-all duration-200 shadow-sm ${
                    selectedGroup?.id === g.id
                      ? "bg-blue-50 border-blue-300 ring-2 ring-blue-100"
                      : "bg-white border-slate-100 hover:bg-slate-50"
                  }`}
                >
                  <div className="flex justify-between items-center">
                    <span className="font-bold text-slate-800">{g.name}</span>
                    <span
                      className={`inline-flex px-2 py-0.5 text-xs font-bold rounded-full capitalize ${
                        g.status === "active"
                          ? "bg-emerald-50 text-emerald-700 border border-emerald-100"
                          : "bg-rose-50 text-rose-700 border border-rose-100"
                      }`}
                    >
                      {g.status}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 font-semibold mt-3">
                    {g.members?.filter((m: any) => m.status === "active").length} Active
                    Members
                  </p>
                </div>
              ))
            ) : (
              <div className="p-8 bg-white border border-dashed border-slate-200 rounded-xl text-center">
                <p className="text-sm text-slate-400">No active groups joined.</p>
              </div>
            )}
          </div>
        </div>

        {/* Dynamic Details & Voting commands */}
        <div className="lg:col-span-2 space-y-6">
          {selectedGroup ? (
            <>
              {/* Mutual solidarity flags */}
              {selectedGroup.status === "suspended" && (
                <div className="p-4 bg-rose-50 border border-rose-100 text-rose-800 rounded-xl flex items-start gap-3">
                  <AlertTriangle className="h-5 w-5 shrink-0 text-rose-600 mt-0.5" />
                  <div>
                    <h4 className="font-bold">Solidarity Lock Active</h4>
                    <p className="text-xs mt-1 text-rose-600">
                      This borrowing circle is suspended because at least one member has
                      an overdue repayment. All other member borrowing profiles are locked
                      until the balances are reconciled.
                    </p>
                  </div>
                </div>
              )}

              {/* Members lists & Invites */}
              <MembersList
                members={selectedGroup.members}
                invitePhone={invitePhone}
                setInvitePhone={setInvitePhone}
                onInviteSubmit={handleInviteSubmit}
                actionMsg={actionMsg}
              />

              {/* Circle voting queue details */}
              <GroupLoansVotingSection
                groupLoans={groupLoans}
                isMounted={isMounted}
                onVote={({ loanId, decision }) =>
                  voteMutation.mutate({ loanId, decision })
                }
              />
            </>
          ) : (
            <div className="h-96 flex flex-col items-center justify-center bg-white rounded-xl border border-dashed border-slate-200 text-slate-400 space-y-2">
              <Users className="h-10 w-10 text-slate-300" />
              <p className="text-sm">
                Select or establish a borrowing circle to manage operations.
              </p>
            </div>
          )}
        </div>
      </div>

      <CreateGroupModal
        isOpen={isCreateOpen}
        onClose={() => setIsCreateOpen(false)}
        newGroupName={newGroupName}
        setNewGroupName={setNewGroupName}
        onSubmit={handleCreateSubmit}
        isPending={createGroupMutation.isPending}
      />
    </div>
  );
}
