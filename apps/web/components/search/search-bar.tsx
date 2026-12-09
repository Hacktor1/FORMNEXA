import { Button } from "../ui/button";
import { Icon } from "../ui/icon";
import { getT } from "../../lib/i18n/dictionaries";
import { DEFAULT_LOCALE, type Locale } from "../../lib/i18n/types";

export type SearchBarProps = {
  action: string;
  name?: string;
  defaultValue?: string;
  placeholder: string;
  label: string;
  hiddenCategory?: string;
  hiddenFields?: Record<string, string>;
  submitLabel?: string;
  locale?: Locale;
  id?: string;
};

export function SearchBar({
  action,
  name = "q",
  defaultValue = "",
  placeholder,
  label,
  hiddenCategory,
  hiddenFields,
  submitLabel,
  locale = DEFAULT_LOCALE,
  id = "search",
}: SearchBarProps) {
  const t = getT(locale);
  return (
    <form
      role="search"
      aria-label={label}
      action={action}
      method="get"
      className="flex items-center gap-2 rounded-xl border border-border bg-surface p-2 shadow-sm transition-colors focus-within:border-accent/60 focus-within:ring-2 focus-within:ring-accent/20"
    >
      <Icon name="search" className="ml-2 h-4 w-4 shrink-0 text-faint" />
      <label htmlFor={id} className="sr-only">
        {label}
      </label>
      <input
        id={id}
        name={name}
        type="text"
        defaultValue={defaultValue}
        placeholder={placeholder}
        autoComplete="off"
        className="h-10 min-w-0 flex-1 bg-transparent text-sm text-foreground outline-none placeholder:text-faint"
      />
      {hiddenCategory ? (
        <input type="hidden" name="category" value={hiddenCategory} />
      ) : null}
      {Object.entries(hiddenFields ?? {}).map(([name, value]) => (
        <input key={name} type="hidden" name={name} value={value} />
      ))}
      <Button type="submit" size="sm" className="shrink-0">
        {submitLabel ?? t("search.submit")}
      </Button>
    </form>
  );
}