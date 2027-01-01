"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { clientApiRequest } from "../../lib/client-api";
import type { CreatorSummary, ProjectSummary } from "../../lib/api";
import { localizedPath } from "../../lib/i18n/routing";
import { getT } from "../../lib/i18n/dictionaries";
import type { Locale } from "../../lib/i18n/types";
import { Button } from "../ui/button";
import { Icon } from "../ui/icon";

type State = { following: boolean };
type Feed = { creators: CreatorSummary[]; projects: ProjectSummary[]; more: boolean };

export function FollowButton({ slug, locale }: { slug: string; locale: Locale }) {
  const t = getT(locale);
  const path = `/api/creators/${encodeURIComponent(slug)}/follow`;
  const [state, setState] = useState<State | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  useEffect(() => {
    let active = true;
    clientApiRequest<State>(path).then((value) => {
      if (active) setState(value);
    }).catch(() => { if (active) setError(true); });
    return () => { active = false; };
  }, [path]);

  async function toggle() {
    setBusy(true);
    setError(false);
    try {
      setState(await clientApiRequest<State>(path, {
        method: !state ? "GET" : state.following ? "DELETE" : "POST",
      }));
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mt-4 flex flex-wrap items-center gap-3">
      <Button type="button" disabled={busy || (!state && !error)}
        variant={state?.following ? "secondary" : "primary"}
        onClick={toggle}>
        <Icon name={state?.following ? "check" : "plus"} />
        {error && !state ? t("common.retry") : state?.following ? t("following.stop") : t("following.start")}
      </Button>
      <span role="status" className="text-xs text-muted">
        {error ? t("following.error") : t("following.private")}
      </span>
    </div>
  );
}

export function Following({ locale }: { locale: Locale }) {
  const t = getT(locale);
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState<Feed | null>(null);
  const [failed, setFailed] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    clientApiRequest<Feed>(`/api/creators/me/following?offset=${offset}`).then((value) => {
      if (active) setData(value);
    }).catch(() => { if (active) setFailed(true); });
    return () => { active = false; };
  }, [offset, retry]);

  function load(next: number) {
    setFailed(false);
    setData(null);
    setOffset(next);
    setRetry(retry + 1);
  }
  if (!failed && (!data || (!offset && !data.creators.length))) return null;
  return (
    <section aria-labelledby="following-title" className="my-6 rounded-xl border border-border bg-surface p-5">
      <h2 className="text-h3" id="following-title">{t("following.title")}</h2>
      <p className="my-2 text-xs text-muted">{failed ? t("following.error") : t("following.private")}</p>
      {failed && <Button onClick={() => load(offset)}>{t("common.retry")}</Button>}
      <div className="flex flex-wrap gap-2">
        {data?.creators.map((creator) => (
          <Link key={creator.slug} href={localizedPath(`/creator/${creator.slug}`, locale)}
            className="break-all rounded-md border border-border px-3 py-2 text-sm hover:text-accent-strong motion-safe:transition-colors">
            {creator.display_name}
          </Link>
        ))}
      </div>
      {Boolean(data?.projects.length) && <h3 className="mt-5 text-sm font-medium">{t("following.updates")}</h3>}
      <ul className="divide-y divide-border">
        {data?.projects.map((project) => (
          <li key={project.slug}>
            <Link className="flex flex-wrap justify-between gap-2 break-all py-3 text-sm hover:text-accent-strong"
              href={localizedPath(`/projects/${project.slug}`, locale)}>
              {project.title}<span className="text-muted">@{project.creator.slug}</span>
            </Link>
          </li>
        ))}
      </ul>
      {offset > 0 && <Button onClick={() => load(offset - 20)}>{t("following.back")}</Button>}
      {data?.more && <Button onClick={() => load(offset + 20)}>{t("following.next")}</Button>}
    </section>
  );
}
