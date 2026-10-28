import {
  api,
  type SandboxAnswer,
  type SandboxAnswerInput,
  type SandboxInteraction,
  type SandboxInteractionInput,
  type SandboxTask,
  type SandboxTaskInput,
  type TaskFamilyCatalog,
} from "../api";

/** Server operations for trying tasks outside a contest. */
export type SandboxBackend = {
  /** Families available in the platform. */
  catalog(signal?: AbortSignal): Promise<TaskFamilyCatalog>;
  generate(input: SandboxTaskInput): Promise<SandboxTask>;
  interact(input: SandboxInteractionInput): Promise<SandboxInteraction>;
  answer(input: SandboxAnswerInput): Promise<SandboxAnswer>;
};

export function serverSandbox(token: string): SandboxBackend {
  return {
    catalog: (signal) => api.listTaskFamilies({ token, signal }),
    generate: (input) => api.generateSandboxTask(input, { token }),
    interact: (input) => api.interactInSandbox(input, { token }),
    answer: (input) => api.answerInSandbox(input, { token }),
  };
}
