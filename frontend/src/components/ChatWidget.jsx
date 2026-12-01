import useNaraConversation from './useNaraConversation';
import { useApp } from '../context/AppContext';
import { cn } from '@/lib/utils';
import { AnimatedAIChat } from './ui/animated-ai-chat';
import './NaraChat.css';

export default function ChatWidget() {
  const { toast } = useApp();
  const conversation = useNaraConversation(toast);
  const { open, setOpen } = conversation;

  return (
    <>
      <AnimatedAIChat conversation={conversation} toast={toast} />

      <button
        type="button"
        onClick={() => setOpen((current) => !current)}
        className={cn(
          'fixed bottom-5 right-5 z-[70] flex h-14 w-14 items-center justify-center rounded-full border border-emerald-300/25 bg-[#09342f] text-white shadow-2xl transition-all hover:scale-105 hover:border-emerald-300/50',
          open && 'hidden',
        )}
        aria-label="Buka Tanya NARA"
        aria-expanded={open}
      >
        <img src="/images/cari-sehat-icon.png" alt="CariSehat" className="h-10 w-10 rounded-full bg-white object-contain" />
      </button>
    </>
  );
}
