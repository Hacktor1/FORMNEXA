import type { Metadata } from "next";
import { ForgotPasswordForm } from "../../components/auth/forgot-password-form";

export const metadata: Metadata = {
  title: "Forgot password — FORMNEXA",
  description: "Request a password reset for your FORMNEXA account.",
};

export default function ForgotPasswordPage() {
  return <ForgotPasswordForm locale="en" />;
}