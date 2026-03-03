"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import type {
  DiagnosticWSMessage,
  DiagnosticStepName,
  DiagnosticStepStatus,
  DiagnosticComplete,
  HealthScoreFactors,
} from "@/lib/types";
import { STEP_ORDER } from "@/lib/constants";

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
const TIMEOUT_MS = 60_000;

export interface StepState {
  name: DiagnosticStepName;
  status: DiagnosticStepStatus;
  detail: string;
}

export interface DiagnosticWSState {
  progress: number;
  steps: Record<DiagnosticStepName, StepState>;
  latestDetail: string;
  isComplete: boolean;
  isFailed: boolean;
  isTimedOut: boolean;
  isConnected: boolean;
  completionData: DiagnosticComplete | null;
}

function initialSteps(): Record<DiagnosticStepName, StepState> {
  return Object.fromEntries(
    STEP_ORDER.map((name) => [name, { name, status: "pending" as const, detail: "" }])
  ) as Record<DiagnosticStepName, StepState>;
}

export function useDiagnosticWebSocket(taskId: string | null): DiagnosticWSState {
  const wsRef = useRef<WebSocket | null>(null);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [state, setState] = useState<DiagnosticWSState>({
    progress: 0,
    steps: initialSteps(),
    latestDetail: "",
    isComplete: false,
    isFailed: false,
    isTimedOut: false,
    isConnected: false,
    completionData: null,
  });

  const resetTimeout = useCallback(() => {
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    timeoutRef.current = setTimeout(() => {
      setState((prev) => ({ ...prev, isTimedOut: true }));
    }, TIMEOUT_MS);
  }, []);

  useEffect(() => {
    if (!taskId) return;

    const url = `${WS_BASE}/ws/diagnostic/${taskId}`;
    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      setState((prev) => ({ ...prev, isConnected: true }));
      resetTimeout();
    };

    ws.onmessage = (event: MessageEvent<string>) => {
      resetTimeout();
      let msg: DiagnosticWSMessage;
      try {
        msg = JSON.parse(event.data) as DiagnosticWSMessage;
      } catch {
        return;
      }

      if (msg.type === "progress") {
        setState((prev) => ({
          ...prev,
          progress: msg.progress,
          latestDetail: msg.detail,
          steps: {
            ...prev.steps,
            [msg.step]: {
              name: msg.step,
              status: msg.status,
              detail: msg.detail,
            },
          },
        }));
      } else if (msg.type === "complete") {
        setState((prev) => ({
          ...prev,
          progress: 100,
          isComplete: true,
          completionData: msg,
        }));
        ws.close();
      } else if (msg.type === "error") {
        setState((prev) => ({
          ...prev,
          isFailed: true,
          latestDetail: msg.message,
        }));
        ws.close();
      }
    };

    ws.onclose = () => {
      setState((prev) => ({ ...prev, isConnected: false }));
      if (timeoutRef.current) clearTimeout(timeoutRef.current);
    };

    ws.onerror = () => {
      setState((prev) => ({ ...prev, isFailed: true, isConnected: false }));
    };

    return () => {
      ws.close();
      if (timeoutRef.current) clearTimeout(timeoutRef.current);
    };
  }, [taskId, resetTimeout]);

  return state;
}
