import type { TaskFamily } from "../api";
import { LevelField } from "./LevelField";
import type { TaskSandboxState } from "./useTaskSandbox";

function FamilyOptions({ families }: { families: readonly TaskFamily[] }) {
  return families.map((family) => (
    <option key={family.key} value={family.key}>
      {`${family.title} · ${family.key}`}
    </option>
  ));
}

export function SandboxControls({ sandbox }: { sandbox: TaskSandboxState }) {
  const {
    catalog,
    family,
    selectFamily,
    variant,
    setVariant,
    seed,
    setSeed,
    busy,
    notice,
    generate,
    reloadCatalog,
  } = sandbox;
  if (!catalog) return null;

  return (
    <form
      className="sandbox-controls"
      onSubmit={(event) => {
        event.preventDefault();
        generate(false);
      }}
    >
      <label className="sandbox-field sandbox-field--family">
        <span>Семейство</span>
        <select
          value={family?.key ?? ""}
          disabled={busy}
          onChange={(event) => {
            const next = catalog.items.find(
              (item) => item.key === event.target.value,
            );
            if (next) selectFamily(next);
          }}
        >
          <FamilyOptions families={catalog.items} />
        </select>
      </label>
      {family && family.variants.length > 0 && (
        <label className="sandbox-field">
          <span>Вариант</span>
          <select
            value={variant}
            disabled={busy}
            onChange={(event) => setVariant(event.target.value)}
          >
            {!family.scriptedOnly && <option value="">Любой</option>}
            {family.variants.map((item) => (
              <option key={item.key} value={item.key}>
                {item.title}
              </option>
            ))}
          </select>
        </label>
      )}
      <LevelField sandbox={sandbox} />
      <label className="sandbox-field">
        <span>Сид, пусто — случайный</span>
        <input
          inputMode="numeric"
          value={seed}
          disabled={busy}
          placeholder="случайный"
          onChange={(event) => setSeed(event.target.value)}
        />
      </label>
      <div className="sandbox-controls__actions">
        <button
          className="sandbox-button sandbox-button--primary"
          type="submit"
          disabled={busy || !family}
        >
          Сгенерировать
        </button>
        <button
          className="sandbox-button"
          type="button"
          disabled={busy || !family}
          onClick={() => generate(true)}
        >
          Другой вариант
        </button>
        <button
          className="sandbox-button"
          type="button"
          disabled={busy}
          onClick={reloadCatalog}
        >
          Обновить список
        </button>
      </div>
      <p className="sandbox-controls__notice" role="alert">
        {notice}
      </p>
    </form>
  );
}
