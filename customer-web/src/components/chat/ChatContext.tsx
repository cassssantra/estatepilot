import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode } from 'react';
import { api } from '../../api/client';
import { ApiError, type ChatMessage } from '../../api/types';

interface ChatCtx {
  messages: ChatMessage[];
  conversationId: string | null;
  /** Lead id returned by the backend chat endpoint; passed through on booking. */
  leadId: string | null;
  sending: boolean;
  open: boolean;
  offline: boolean;
  setOpen: (v: boolean) => void;
  send: (text: string) => Promise<void>;
  retryLast: () => Promise<void>;
  reset: () => void;
}

const Ctx = createContext<ChatCtx | null>(null);

const uid = () => `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

export function ChatProvider({ children }: { children: ReactNode }) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [leadId, setLeadId] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [open, setOpen] = useState(false);
  const [offline, setOffline] = useState(false);
  const lastUserText = useRef<string>('');
  const convRef = useRef<string | null>(null);

  const doSend = useCallback(async (text: string, addUser: boolean) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    lastUserText.current = trimmed;
    if (addUser) {
      setMessages((m) => [
        ...m,
        { id: uid(), role: 'user', content: trimmed, timestamp: new Date().toISOString() },
      ]);
    }
    setSending(true);
    try {
      // Reply content comes only from the backend; nothing is faked client-side.
      const reply = await api.sendChat(trimmed, convRef.current);
      if (reply.conversationId) {
        convRef.current = reply.conversationId;
        setConversationId(reply.conversationId);
      }
      if (reply.lead?.leadId) setLeadId(reply.lead.leadId);
      setOffline(false);
      setMessages((m) => [
        ...m.filter((x) => !x.error),
        {
          id: uid(),
          role: 'assistant',
          content: reply.assistantMessage,
          timestamp: new Date().toISOString(),
          recommendations: reply.recommendations,
          slots: reply.slots,
          appointment: reply.appointment,
          leadId: reply.lead?.leadId ?? null,
        },
      ]);
    } catch (e) {
      const err = e instanceof ApiError ? e : new ApiError('server', 'Unexpected error');
      setOffline(err.kind === 'offline');
      setMessages((m) => [
        ...m.filter((x) => !x.error),
        {
          id: uid(),
          role: 'system',
          error: true,
          content:
            err.kind === 'offline'
              ? 'The concierge is unreachable right now. Your message was not delivered — please try again once the service is back.'
              : err.message,
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setSending(false);
    }
  }, []);

  const value = useMemo<ChatCtx>(
    () => ({
      messages,
      conversationId,
      leadId,
      sending,
      open,
      offline,
      setOpen,
      send: (t) => doSend(t, true),
      retryLast: () => doSend(lastUserText.current, false),
      reset: () => {
        convRef.current = null;
        setConversationId(null);
        setLeadId(null);
        setMessages([]);
        setOffline(false);
      },
    }),
    [messages, conversationId, leadId, sending, open, offline, doSend],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useChat(): ChatCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error('useChat must be used within ChatProvider');
  return c;
}
