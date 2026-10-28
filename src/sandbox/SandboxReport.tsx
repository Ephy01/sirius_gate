import { verdict, type TaskSandboxState } from "./useTaskSandbox";

/** What is shown above the task: which variant is open and what went wrong. */
export function SandboxReport({ sandbox }: { sandbox: TaskSandboxState }) {
  const { run, busy, failure } = sandbox;
  let failureTitle = "Запрос не выполнен";
  if (failure?.inTaskCode) {
    failureTitle = "Код задачи завершился ошибкой";
  } else if (failure?.rejectedState !== undefined) {
    failureTitle = "Клиент не смог показать состояние задачи";
  }

  return (
    <>
      {run && (
        <p className="sandbox-run">
          <span>Вариант {run.number}</span>
          <span>{run.family}</span>
          <span>версия {run.generatorVersion}</span>
          {run.subKind && <span>вариант {run.subKind}</span>}
          <span>сложность {run.difficulty}</span>
          <span>
            сид <b>{run.seed}</b>
          </span>
          {run.closed && <span>задача закрыта</span>}
          {run.evaluation && <span>проверка: {verdict(run.evaluation)}</span>}
        </p>
      )}
      {failure && (
        <div
          className={`sandbox-failure${
            failure.inTaskCode || failure.rejectedState !== undefined
              ? " sandbox-failure--task"
              : ""
          }`}
          role="alert"
        >
          <strong>{failureTitle}</strong>
          <pre>{failure.message}</pre>
          {failure.rejectedState !== undefined && (
            <details>
              <summary>Состояние, которое клиент не смог показать</summary>
              <pre>{JSON.stringify(failure.rejectedState, null, 2)}</pre>
            </details>
          )}
          {failure.retry && (
            <button
              className="sandbox-button"
              type="button"
              disabled={busy}
              onClick={failure.retry}
            >
              Повторить
            </button>
          )}
        </div>
      )}
    </>
  );
}
