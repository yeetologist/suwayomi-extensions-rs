type KeyHolder = { kid: string; material: () => ArrayLike<number> | null };

const scope = globalThis as unknown as Record<string, unknown>;

const isKeyHolder = (value: unknown): value is KeyHolder =>
  !!value &&
  typeof value === "object" &&
  typeof (value as KeyHolder).kid === "string" &&
  typeof (value as KeyHolder).material === "function";

const findKey = (): string | null => {
  for (const name of Object.getOwnPropertyNames(globalThis)) {
    let value: unknown;
    try {
      value = scope[name];
    } catch {
      continue;
    }
    if (!isKeyHolder(value)) continue;
    const material = value.material();
    if (material && material.length === 1088) {
      return `${value.kid},${Array.from(material).join(",")}`;
    }
  }
  return null;
};

scope.__comixKey = findKey();
