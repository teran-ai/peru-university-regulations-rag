import Link from "next/link";

import { PageHeader } from "@/shared/ui";

export default function NotFound() {
  return (
    <>
      <PageHeader title="Página no encontrada" lead="La dirección no existe en esta demo." />
      <Link href="/" className="text-accent underline underline-offset-2">
        Volver al inicio
      </Link>
    </>
  );
}
