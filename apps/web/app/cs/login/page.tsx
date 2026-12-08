import type { Metadata } from "next";
import { LoginForm } from "../../../components/auth/login-form";
import { safeNextFromParams } from "../../../lib/auth-redirect";

export const metadata: Metadata = {
  title: "Přihlášení — FORMNEXA",
  description: "Přihlaste se ke svýmu účtu FORMNEXA.",
};

type PageProps = {
  searchParams: Promise<{ next?: string | string[]; redirect?: string | string[] }>;
};

export default async function LoginPage({ searchParams }: PageProps) {
  const next = safeNextFromParams(await searchParams);
  return <LoginForm locale="cs" next={next} />;
}