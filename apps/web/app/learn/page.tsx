import { LearnPage, type LearnParams } from "../../components/pages/learn-page";

export const dynamic = "force-dynamic";
export const metadata = { title: "Learn · FORMNEXA" };

export default async function Learn({
  searchParams,
}: {
  searchParams: Promise<LearnParams>;
}) {
  return <LearnPage locale="en" params={await searchParams} />;
}
