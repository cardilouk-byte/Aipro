/** État applicatif partagé (React context + reducer, sans dépendance externe). */

import { createContext, useContext, useEffect, useMemo, useReducer, type ReactNode } from "react";
import { getHealth } from "../api/client";
import type { AvatarUiState, Health } from "../api/types";

interface AppState {
  avatarState: AvatarUiState;
  health: Health | null;
  coreOnline: boolean;
  activeConversationId: string | null;
}

type Action =
  | { type: "setAvatarState"; state: AvatarUiState }
  | { type: "setHealth"; health: Health | null }
  | { type: "setCoreOnline"; online: boolean }
  | { type: "setActiveConversation"; id: string | null };

const initialState: AppState = {
  avatarState: "idle",
  health: null,
  coreOnline: false,
  activeConversationId: null,
};

function reducer(state: AppState, action: Action): AppState {
  switch (action.type) {
    case "setAvatarState":
      return { ...state, avatarState: action.state };
    case "setHealth":
      return { ...state, health: action.health, coreOnline: action.health !== null };
    case "setCoreOnline":
      return { ...state, coreOnline: action.online };
    case "setActiveConversation":
      return { ...state, activeConversationId: action.id };
    default:
      return state;
  }
}

interface AppContextValue {
  state: AppState;
  dispatch: React.Dispatch<Action>;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  useEffect(() => {
    let cancelled = false;
    const poll = async () => {
      try {
        const health = await getHealth();
        if (!cancelled) dispatch({ type: "setHealth", health });
      } catch {
        if (!cancelled) dispatch({ type: "setHealth", health: null });
      }
    };
    poll();
    const interval = setInterval(poll, 10_000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  const value = useMemo(() => ({ state, dispatch }), [state]);
  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp(): AppContextValue {
  const context = useContext(AppContext);
  if (!context) throw new Error("useApp doit être utilisé dans AppProvider.");
  return context;
}
