import ChatWindow from '../components/chat/ChatWindow';
import { useChat } from '../components/chat/ChatContext';
import OfflineBanner from '../components/ui/OfflineBanner';

export default function ConciergePage() {
  const { offline } = useChat();
  return (
    <div className="container-x pb-12 pt-28">
      <p className="eyebrow">AI Concierge</p>
      <h1 className="mt-3 text-3xl font-bold tracking-tight sm:text-5xl">Tell us what you're looking for</h1>
      <p className="mt-3 max-w-xl text-muted">
        Recommendations and visit times come from the Skyline demo system. Share personal details only if you
        wish.
      </p>
      {offline && (
        <div className="mt-6">
          <OfflineBanner message="The concierge service is offline. Messages cannot be delivered until it is back." />
        </div>
      )}
      <div className="mx-auto mt-8 flex h-[min(680px,calc(100dvh-14rem))] max-w-3xl flex-col overflow-hidden rounded-3xl border border-white/10 bg-deep">
        <ChatWindow className="min-h-0 flex-1" />
      </div>
    </div>
  );
}
