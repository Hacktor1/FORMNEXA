"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import type { ModelDetail, OwnerModelDetail } from "../../lib/api";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import type { Locale } from "../../lib/i18n/types";
import { ModelForm } from "./model-form";
import { ModelFileManager } from "./model-file-manager";
import { ModelPublishPanel } from "./model-publish-panel";

type ModelWorkspaceEditorProps = {
  locale: Locale;
  initialModel: OwnerModelDetail | null;
};

export function ModelWorkspaceEditor({
  locale,
  initialModel,
}: ModelWorkspaceEditorProps) {
  const t = getT(locale);
  const router = useRouter();
  const [model, setModel] = useState<OwnerModelDetail | null>(initialModel);
  const [notice, setNotice] = useState<string | null>(null);

  function handleSaved(next: ModelDetail) {
    const owner = next as OwnerModelDetail;
    setModel(owner);
    setNotice(
      initialModel
        ? t("modelForm.updateSuccess")
        : t("modelForm.createSuccess"),
    );
    if (!initialModel) {
      router.push(localizedPath(`/workspace/models/${next.slug}/edit`, locale));
      router.refresh();
    } else {
      router.refresh();
    }
  }

  return (
    <div className="mx-auto w-full max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-eyebrow">{t("workspace.title")}</p>
          <h1 className="text-h1 mt-2">
            {initialModel
              ? t("modelForm.editTitle")
              : t("modelForm.newTitle")}
          </h1>
          <p className="text-small mt-2 max-w-2xl text-muted">
            {initialModel
              ? t("modelForm.workspaceEditHint")
              : t("modelForm.workspaceCreateHint")}
          </p>
        </div>
        <Link
          href={localizedPath("/workspace/models", locale)}
          className="inline-flex h-10 items-center gap-2 rounded-md border border-border px-4 text-sm font-medium text-foreground transition-colors hover:bg-surface-2"
        >
          {t("workspace.modelsLink")}
        </Link>
      </div>

      {notice ? (
        <div
          role="status"
          className="mt-5 rounded-lg border border-success/30 bg-success/10 px-4 py-3 text-sm text-success"
        >
          {notice}
        </div>
      ) : null}

      <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] lg:items-start">
        <div className="space-y-6">
          <ModelForm locale={locale} model={model} onSaved={handleSaved} />
          {model ? (
            <ModelPublishPanel
              locale={locale}
              model={model}
              onModelChange={setModel}
            />
          ) : null}
        </div>
        {model ? (
          <ModelFileManager
            locale={locale}
            model={model}
            onModelChange={setModel}
          />
        ) : (
          <div className="rounded-2xl border border-border bg-surface p-6 shadow-sm">
            <p className="text-small text-muted">
              {t("modelForm.createFirstHint")}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}