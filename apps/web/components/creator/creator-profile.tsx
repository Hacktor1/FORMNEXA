import Link from "next/link";
import { Badge } from "../ui/badge";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { localizedPath } from "../../lib/i18n/routing";
import { formatDate } from "../../lib/i18n/format";
import type { Locale } from "../../lib/i18n/types";
import type { CreatorProfile } from "../../lib/api";

export function CreatorProfile({
  locale,
  creator,
  editable = false,
}: {
  locale: Locale;
  creator: CreatorProfile;
  editable?: boolean;
}) {
  const t = getT(locale);
  const initials = creator.display_name
    .trim()
    .split(/\s+/)
    .map((part) => part.charAt(0))
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <section className="rounded-2xl border border-border bg-surface p-6 shadow-sm sm:p-8">
      <div className="flex flex-col gap-5 sm:flex-row sm:items-start">
        <div className="grid h-20 w-20 shrink-0 place-items-center overflow-hidden rounded-2xl border border-border bg-accent/10 text-lg font-semibold text-accent-strong">
          {creator.profile_image_url ? (
            <img
              src={creator.profile_image_url}
              alt={creator.display_name}
              width={80}
              height={80}
              className="h-full w-full object-cover"
            />
          ) : (
            <span>{initials || "F"}</span>
          )}
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-h2">{creator.display_name}</h1>
            <Badge tone="accent">{t("creator.publicProfile")}</Badge>
          </div>
          <p className="text-small mt-1 font-mono text-muted">@{creator.slug}</p>

          {creator.biography ? (
            <p className="text-body mt-3 whitespace-pre-line text-muted">
              {creator.biography}
            </p>
          ) : (
            <p className="text-small mt-3 text-muted">
              {t("creator.biographyMissing")}
            </p>
          )}

          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-small text-muted">
            {creator.website ? (
              <a
                href={creator.website}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-accent-strong hover:underline"
              >
                {t("creator.website")}
                <Icon name="external" className="h-3.5 w-3.5" />
              </a>
            ) : null}
            <span>
              {t("creator.created")}: {formatDate(creator.created_at, locale)}
            </span>
            <span>
              {t("creator.updated")}: {formatDate(creator.updated_at, locale)}
            </span>
          </div>
        </div>
      </div>

      {editable ? (
        <div className="mt-6 border-t border-border pt-4">
          <Link
            href={localizedPath("/creator/edit", locale)}
            className="inline-flex items-center gap-2 rounded-md border border-border bg-surface-2 px-3 py-2 text-sm text-foreground transition-colors hover:bg-elevated"
          >
            <Icon name="pencil" className="h-4 w-4" />
            {t("creator.editProfile")}
          </Link>
        </div>
      ) : null}
    </section>
  );
}