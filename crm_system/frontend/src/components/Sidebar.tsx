"use client";
import Link from "next/link";
import { useAuth } from "@/lib/auth-context";

const links = [
  { href: "/leads", label: "Leads" },
  { href: "/listings", label: "Rentals" },
  { href: "/customers", label: "Customers" },
  { href: "/activities", label: "Activities" },
  { href: "/rules", label: "Rules" },
];

export function Sidebar() {
  const { user, logout } = useAuth();

  return (
    <aside className="fixed inset-y-0 left-0 w-56 bg-gray-900 text-white flex flex-col">
      <div className="p-4 text-lg font-bold border-b border-gray-700">CRM</div>
      <nav className="flex-1 p-3 space-y-1">
        {links.map((l) => (
          <Link
            key={l.href}
            href={l.href}
            className="block px-3 py-2 rounded hover:bg-gray-700 transition-colors"
          >
            {l.label}
          </Link>
        ))}
      </nav>
      {user && (
        <div className="p-3 border-t border-gray-700">
          <div className="text-sm text-gray-400">{user.username}</div>
          <div className="text-xs text-gray-500 capitalize">{user.role}</div>
          <button
            onClick={logout}
            className="mt-2 text-xs text-red-400 hover:text-red-300"
          >
            Logout
          </button>
        </div>
      )}
    </aside>
  );
}
