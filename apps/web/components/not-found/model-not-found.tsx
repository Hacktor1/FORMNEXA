import { ButtonLink } from "../ui/button-link";
import { EmptyState } from "../ui/empty-state";
import { Icon } from "../ui/icon";

export default function ModelNotFound() {
  return (
    <main className="mx-auto w-full max-w-3xl px-4 py-20 sm:px-6 lg:px-8">
      <EmptyState
        title="Model nenalezen"
        description="Odkaz mohl být neplatný nebo model byl odstraněn. Zkuste prohledat knihovnu."
        action={
          <ButtonLink href="/explore" variant="primary" size="sm">
            Prohledat knihovnu
          </ButtonLink>
        }
        icon={<Icon name="cube" className="h-5 w-5" />}
      />
    </main>
  );
}