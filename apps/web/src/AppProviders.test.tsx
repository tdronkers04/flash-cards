import { useQuery } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { AppProviders } from "./AppProviders";

function DeckName() {
  const { data } = useQuery({
    queryKey: ["deck-name"],
    queryFn: () => Promise.resolve("Spanish verbs"),
  });
  return <p>{data ?? "Loading"}</p>;
}

test("components inside the providers can load data with a query", async () => {
  render(
    <AppProviders>
      <DeckName />
    </AppProviders>,
  );

  expect(await screen.findByText("Spanish verbs")).toBeVisible();
});
