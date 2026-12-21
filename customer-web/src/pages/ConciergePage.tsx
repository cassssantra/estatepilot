import ChatWindow from '../components/chat/ChatWindow';
import { useChat } from '../components/chat/ChatContext';
import OfflineBanner from '../components/ui/OfflineBanner';
import { PHOTOS } from '../lib/assets';
import { Sparkles } from 'lucide-react';

export default function ConciergePage() {
  const { offline } = useChat();
  return (
    <div className="concierge-page container-x">
      <div className="concierge-editorial">
        <img src={PHOTOS.dusk} alt="Modern architectural residence at twilight" />
        <div className="concierge-intro">
          <p className="eyebrow"><Sparkles size={16} aria-hidden /> Private concierge</p>
          <h1>Home begins<br />with a <em>conversation.</em></h1>
          <p>Tell us what matters most. Explore tailored suggestions and request private visits through the Skyline demo system.</p>
        </div>
      </div>
      <div className="concierge-panel">
        <div className="concierge-title"><span className="concierge-orb"><Sparkles size={24} aria-hidden /></span><div><h2>Skyline Concierge</h2><p>{offline ? 'Service unavailable' : 'AI property assistant'} · Demo</p></div></div>
        {offline && <div className="px-4 pt-4"><OfflineBanner message="The concierge service is offline. Messages cannot be delivered until it is back." /></div>}
        <ChatWindow className="min-h-0 flex-1" />
      </div>
    </div>
  );
}
