"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ApiError } from "../../lib/api";
import {
  clientDeleteProject,
  clientPublishProject,
  clientUnpublishProject,
} from "../../lib/client-api";
import { Button } from "../ui/button";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import type { ProjectStatus } from "../../lib/api";

export function ProjectActions({
  locale,
  slug,
  status,
}: {
  locale: Locale;
  slug: string;
  status: ProjectStatus;
}) {
  const t = getT(locale);
  const router = useRouter();
  const [busy, setBusy] = useState<"publish" | "unpublish" | "delete" | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const editHref = localizedPath(`/workspace/projects/${slug}/edit`, locale);

  async function run(action: "publish" | "unpublish" | "delete") {
    setBusy(action);
    setError(null);
    setMessage(null);

    try {
      if (action === "publish") {
        await clientPublishProject(slug);
        setMessage(t("project.publishSuccess"));
      } else if (action === "unpublish") {
        await clientUnpublishProject(slug);
        setMessage(t("project.unpublishSuccess"));
      } else {
        const confirmed = window.confirm(t("project.deleteConfirm"));
        if (!confirmed) {
          setBusy(null);
          return;
        }
        await clientDeleteProject(slug);
        setMessage(t("project.deleteSuccess"));
      }
      router.refresh();
    } catch (caught) {
      setError(
        caught instanceof ApiError && caught.status === 401
          ? t("projectForm.loginError")
          : t("common.error"),
      );
      setBusy(null);
    }
  }

  return (
    <div className="mt-3 flex flex-wrap items-center gap-2">
      <Link
        href={editHref}
        className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
      >
        <Icon name="pencil" className="h-4 w-4" />
        {t("workspace.edit")}
      </Link>

      {status === "draft" ? (
        <Button
          type="button"
          size="sm"
          variant="primary"
          disabled={busy !== null}
          onClick={() => run("publish")}
        >
          {busy === "publish" ? t("project.saving") : t("project.publish")}
        </Button>
      ) : (
        <Button
          type="button"
          size="sm"
          variant="secondary"
          disabled={busy !== null}
          onClick={() => run("unpublish")}
        >
          {busy === "unpublish" ? t("project.saving") : t("project.unpublish")}
        </Button>
      )}

      <Button
        type="button"
        size="sm"
        variant="ghost"
        disabled={busy !== null}
        onClick={() => run("delete")}
        className="text-danger hover:bg-danger/10"
      >
        <Icon name="trash" className="h-4 w-4" />
        {busy === "delete" ? t("project.deleting") : t("project.delete")}
      </Button>

      {message ? (
        <span role="status" className="text-xs text-success">
          {message}
        </span>
      ) : null}
      {error ? (
        <span role="alert" className="text-xs text-danger">
          {error}
        </span>
      ) : null}
    </div>
  );
}