import { useMemo } from "react";
import { DiagnosticsPanel } from "../sandbox/DiagnosticsPanel";
import { serverSandbox } from "../sandbox/backend";
import { SandboxControls } from "../sandbox/SandboxControls";
import { SandboxReport } from "../sandbox/SandboxReport";
import { SandboxStage } from "../sandbox/SandboxStage";
import { useTaskSandbox } from "../sandbox/useTaskSandbox";
import "../sandbox/sandbox.css";

/** Generates a task and plays it as a participant would, without a contest. */
export function TaskSandbox({
  token,
  onClose,
}: {
  token: string;
  onClose: () => void;
}) {
  const sandbox = useTaskSandbox(useMemo(() => serverSandbox(token), [token]));
  const { catalog, catalogError, reloadCatalog, run } = sandbox;

  function renderControls() {
    if (catalogError)
      return (
        <div className="sandbox-state" role="alert">
          <p>{catalogError}</p>
          <button
            className="sandbox-button"
            type="button"
            onClick={reloadCatalog}
          >
            Повторить
          </button>
        </div>
      );
    if (!catalog)
      return (
        <p className="sandbox-state" role="status">
          Загружаем семейства задач…
        </p>
      );
    return <SandboxControls sandbox={sandbox} />;
  }

  return (
    <div className="sandbox-page">
      <div className="sandbox-screen">
        <header className="sandbox-bar">
          <div className="sandbox-bar__heading">
            <div>
              <p className="eyebrow">Песочница задач</p>
              <h1>Проверка задачи</h1>
            </div>
            <button className="sandbox-button" type="button" onClick={onClose}>
              Закрыть
            </button>
          </div>
          {renderControls()}
          <SandboxReport sandbox={sandbox} />
        </header>
        <SandboxStage
          sandbox={sandbox}
          emptyHint="Выберите семейство и нажмите «Сгенерировать»: задача откроется так, как её увидит участник."
        />
      </div>
      <DiagnosticsPanel run={run} />
    </div>
  );
}
