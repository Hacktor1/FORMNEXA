import type { Metadata } from "next";
import { ForgotPasswordForm } from "../../../components/auth/forgot-password-form";

export const metadata: Metadata = {
  title: "Zapomnělo jste heslo — FORMNEXA",
  description: "Vyžádejte reset hesla pro účet FORMNEXA.",
};

export default function ForgotPasswordPage() {
  return <ForgotPasswordForm locale="cs" />;
}