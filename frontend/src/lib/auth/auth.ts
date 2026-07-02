import NextAuth from 'next-auth';
import CredentialsProvider from 'next-auth/providers/credentials';
import { authConfig } from './auth.config';

// Handles server-internal routing address translation during SSR lifecycle steps
const INTERNAL_API_ENDPOINT = process.env.BACKEND_INTERNAL_API_URL || 'http://backend:8000/api';

export const { auth, signIn, signOut, handlers: { GET, POST } } = NextAuth({
  secret: process.env.NEXTAUTH_SECRET,
  ...authConfig,
  providers: [
    CredentialsProvider({
      name: 'Credentials',
      credentials: {
        phone: { label: 'Phone', type: 'text' },
        password: { label: 'Password', type: 'password' },
      },
      async authorize(credentials) {
        if (!credentials?.phone || !credentials?.password) return null;

        try {
          const response = await fetch(`${INTERNAL_API_ENDPOINT}/auth/login/`, {
            method: 'POST',
            body: JSON.stringify({
              phone: credentials.phone,
              password: credentials.password,
            }),
            headers: { 'Content-Type': 'application/json' },
          });

          const payload = await response.json();

          if (response.ok && payload?.data) {
            const user = payload.data.user;
            const access = payload.data.access;
            const refresh = payload.data.refresh;

            return {
              id: user.id,
              phone: user.phone,
              role: user.role,
              accessToken: access,
              refreshToken: refresh,
            };
          }
          return null;
        } catch (error) {
          console.error('[NEXTAUTH AUTHORIZATION EXCEPTION]:', error);
          return null;
        }
      },
    }),
  ],
});