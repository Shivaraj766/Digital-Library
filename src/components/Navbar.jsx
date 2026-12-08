'use client';

import { BookOpen } from 'lucide-react';
import Link from 'next/link';
import { signOut } from '@/app/auth/signout/actions';

const Navbar = ({ signedIn }) => {
  return (
    <nav className="navbar">
      <div className="navbar-container">
        <div className="navbar-brand">
          <div className="navbar-logo">
            <BookOpen className="w-6 h-6 text-cyan-400" />
          </div>
          <span className="navbar-title">Digital Library</span>
        </div>
        <div className="navbar-links">
          {signedIn ? (
            <form action={signOut}>
              <button className="navbar-auth" type="submit">
                Log out
              </button>
            </form>
          ) : (
            <Link href="/login">Log in</Link>
          )}
        </div>
      </div>
    </nav>
  );
};

export default Navbar;
