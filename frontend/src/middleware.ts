import NextAuth from 'next-auth';
import { authConfig } from '@/lib/auth/auth.config';
import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

// Use only the edge-compatible config (no CredentialsProvider) for middleware
const { auth } = NextAuth(authConfig);

export async function middleware(request: NextRequest) {
  const session = await auth();
  const { pathname } = request.nextUrl;

  // Define dashboard visibility layers by user role
  const isDashboardRoute =
    pathname.startsWith('/loans') ||
    pathname.startsWith('/groups') ||
    pathname.startsWith('/payments') ||
    pathname.startsWith('/profile');

  if (isDashboardRoute && !session) {
    return NextResponse.redirect(new URL('/login', request.url));
  }

  // Handle role segregation safeguards
  if (session) {
    const userRole = (session.user as any)?.role;
    if (
      pathname.startsWith('/admin-dashboard') &&
      userRole !== 'admin' &&
      userRole !== 'loan_officer'
    ) {
      return NextResponse.redirect(new URL('/', request.url));
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/((?!api|_next/static|_next/image|favicon.ico).*)'],
};