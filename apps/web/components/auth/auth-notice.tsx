import type { ReactNode } from "react";

export function AuthError({ children }: { children: ReactNode }) {
  return (
    <div
      role="alert"
      className="rounded-md border border-danger/30 bg-danger/10 p-3 text-xs text-danger"
    >
      {children}
    </div>
  );
}

export function AuthSuccess({ children }: { children: ReactNode }) {
  return (
    <div
      role="status"
      className="rounded-md border border-success/30 bg-success/10 p-3 text-xs text-success"
    >
      {children}
    </div>
  );
}