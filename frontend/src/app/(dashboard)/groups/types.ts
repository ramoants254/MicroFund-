export interface GroupMember {
  id: number;
  user: number; // user.id
  phone: string;
  role: string;
  status: string;
  kyc_status: string;
  joined_at: string;
}

export interface Group {
  id: string;
  name: string;
  status: string;
  created_at: string;
  created_by: number;
  members: GroupMember[];
}

export interface GroupLoan {
  id: string;
  group: string;
  requested_by: string;
  total_amount: string;
  status: string;
  created_at: string;
  votes_summary: {
    eligible_voters: number;
    approved_votes: number;
    rejected_votes: number;
    approval_rate_pct: number;
  };
}
