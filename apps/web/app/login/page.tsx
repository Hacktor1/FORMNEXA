import type { Metadata } from "next";
import { LoginForm } from "../../components/auth/login-form";
import { safeNextFromParams } from "../../lib/auth-redirect";

export const metadata: Metadata = {
  title: "Sign in — FORMNEXA",
  description: "Sign in to your FORMNEXA account.",
};

type PageProps = {
  searchParams: Promise<{ next?: string | string[]; redirect?: string | string[] }>;
};

export default async function LoginPage({ searchParams }: PageProps) {
  const next = safeNextFromParams(await searchParams);
  return <LoginForm locale="en" next={next} />;
}