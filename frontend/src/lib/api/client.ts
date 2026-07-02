import { getSession, signOut } from "next-auth/react";

// In client-side context, requests go through the Nginx proxy via "/api"
// In server-side Next.js context, requests route internally to backend container
const getBaseUrl = () => {
  if (typeof window === "undefined") {
    return process.env.BACKEND_INTERNAL_API_URL || "http://backend:8000/api";
  }
  return process.env.NEXT_PUBLIC_API_URL || "/api";
};

export async function apiRequest(endpoint: string, options: RequestInit = {}) {
  const baseUrl = getBaseUrl();
  console.log("[apiRequest] baseUrl:", baseUrl, "endpoint:", endpoint);
  let session = null;
  try {
    session = await getSession();
  } catch (e) {
    console.log("[apiRequest] getSession error:", e);
    // Ignore session errors for public endpoints
  }
  const headers = new Headers(options.headers);

  headers.set("Content-Type", "application/json");
  if (session?.accessToken) {
    headers.set("Authorization", `Bearer ${session.accessToken}`);
  }

  try {
    const response = await fetch(`${baseUrl}${endpoint}`, {
      ...options,
      headers,
    });
    console.log("[apiRequest] response status:", response.status);

    // Handle token expiration validation
    if (response.status === 401 && typeof window !== "undefined") {
      signOut({ callbackUrl: "/login" });
      throw new Error("Session expired. Please log in again.");
    }

    let payload;
    try {
      payload = await response.json();
      console.log("[apiRequest] payload:", payload);
    } catch (jsonError) {
      console.log("[apiRequest] json error:", jsonError);
      // If response is not JSON, return error
      return {
        status: "error",
        message: "Invalid response from server.",
        errors: null,
        data: null
      };
    }

    if (!response.ok) {
      console.log("[apiRequest] response not ok, returning error payload");
      return {
        status: "error",
        message: payload?.message || "An unexpected error occurred.",
        errors: payload?.errors || null,
        data: null
      };
    }

    return payload;
  } catch (error: any) {
    console.log("[apiRequest] fetch error:", error);
    return {
      status: "error",
      message: error.message || "Failed to communicate with gateway.",
      errors: null,
      data: null
    };
  }
}