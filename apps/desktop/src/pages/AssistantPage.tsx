/** Assistant : avatar + conversation en direct. */

import { useState } from "react";
import { AvatarCanvas } from "../components/AvatarCanvas";
import { ChatPanel } from "../components/ChatPanel";
import { useApp } from "../state/appState";

export function AssistantPage() {
  const { state, dispatch } = useApp();
  const [conversationId, setConversationId] = useState<string | null>(state.activeConversationId);

  return (
    <div className="page">
      <div className="assistant-layout">
        <div className="assistant-avatar">
          <AvatarCanvas state={state.avatarState} height="340px" />
        </div>
        <div className="assistant-chat">
          <div className="row-gap">
            <button
              type="button"
              className="btn"
              onClick={() => {
                setConversationId(null);
                dispatch({ type: "setActiveConversation", id: null });
              }}
            >
              Nouvelle conversation
            </button>
          </div>
          <ChatPanel
            conversationId={conversationId}
            onConversationCreated={setConversationId}
          />
        </div>
      </div>
    </div>
  );
}
