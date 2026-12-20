import { Suspense } from "react";
import { SessionScreen } from "./session-screen";

async function SessionRoute({ params }: PageProps<"/sessions/[id]">) {
  const { id } = await params;
  return <SessionScreen key={id} id={id} />;
}

export default function SessionPage(props: PageProps<"/sessions/[id]">) {
  return (
    <Suspense fallback={<main aria-busy="true" />}>
      <SessionRoute {...props} />
    </Suspense>
  );
}
