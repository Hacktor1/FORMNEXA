import type { Metadata } from "next";
import { RegisterForm } from "../../../components/auth/register-form";
import { safeNextFromParams } from "../../../lib/auth-redirect";

export const metadata: Metadata = {
  title: "Vytvořit účet — FORMNEXA",
  description: "Vytvořte účet FORMNEXA pro ověření e-mailu.",
};

type PageProps = {
  searchParams: Promise<{ next?: string | string[]; redirect?: string | string[] }>;
};

export default async function RegisterPage({ searchParams }: PageProps) {
  const next = safeNextFromParams(await searchParams);
  return <RegisterForm locale="cs" next={next} />;
}