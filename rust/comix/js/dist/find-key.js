(() => {
  // find-key.ts
  var scope = globalThis;
  var isKeyHolder = (value) => !!value && typeof value === "object" && typeof value.kid === "string" && typeof value.material === "function";
  var findKey = () => {
    for (const name of Object.getOwnPropertyNames(globalThis)) {
      let value;
      try {
        value = scope[name];
      } catch {
        continue;
      }
      if (!isKeyHolder(value))
        continue;
      const material = value.material();
      if (material && material.length === 1088) {
        return `${value.kid},${Array.from(material).join(",")}`;
      }
    }
    return null;
  };
  scope.__comixKey = findKey();
})();
