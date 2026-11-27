export function load(x: { items?: string[] }) {
  const items = x.items ?? [];
  try {
    return items.length;
  } catch {}
  // @ts-ignore
  const y: number = "a";
  // eslint-disable-next-line no-console
  console.log(y);
}
