import type { UnknownRecord } from "../api";
import { verdict, type SandboxRun } from "./useTaskSandbox";

function Json({ value }: { value: unknown }) {
  return <pre className="sandbox-json">{JSON.stringify(value, null, 2)}</pre>;
}

function Evaluation({ evaluation }: { evaluation: UnknownRecord | null }) {
  if (!evaluation) {
    return (
      <p className="sandbox-card__empty">
        Появится после ответа или хода, который завершает задачу.
      </p>
    );
  }
  const { correct } = evaluation;
  return (
    <>
      <p
        className={`sandbox-verdict${
          correct === true
            ? " sandbox-verdict--correct"
            : correct === false
              ? " sandbox-verdict--wrong"
              : ""
        }`}
      >
        {verdict(evaluation)}
      </p>
      <Json value={evaluation} />
    </>
  );
}

export function DiagnosticsPanel({ run }: { run: SandboxRun | null }) {
  if (!run) return null;
  return (
    <section className="sandbox-diagnostics" aria-label="Данные для проверки задачи">
      <article className="sandbox-card">
        <h2>Эталон</h2>
        {run.state.referenceAnswer === null ? (
          <p className="sandbox-card__empty">
            Семейство не сообщает эталонный ответ.
          </p>
        ) : (
          <p>
            <code>{run.state.referenceAnswer}</code>
          </p>
        )}
        {run.state.referenceCommands.length > 0 && (
          <ol className="sandbox-commands" aria-label="Команды решения">
            {run.state.referenceCommands.map((command, index) => (
              <li key={index}>
                <code>{command}</code>
              </li>
            ))}
          </ol>
        )}
        {run.state.details.map((line, index) => (
          <p className="sandbox-card__detail" key={index}>
            {line}
          </p>
        ))}
      </article>
      <article className="sandbox-card">
        <h2>Последняя проверка</h2>
        <Evaluation evaluation={run.evaluation} />
      </article>
      <article className="sandbox-card sandbox-card--wide">
        <h2>Состояние задачи: закрытое и открытое</h2>
        <pre className="sandbox-json">{run.state.stateText}</pre>
      </article>
    </section>
  );
}
