import {
  LearnPage,
  type LearnParams,
} from "../../../components/pages/learn-page";

export const dynamic = "force-dynamic";
export const metadata = { title: "Návody · FORMNEXA" };

export default async function Learn({
  searchParams,
}: {
  searchParams: Promise<LearnParams>;
}) {
  return <LearnPage locale="cs" params={await searchParams} />;
}
