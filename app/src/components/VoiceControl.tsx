import { Mic, Volume, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import useVoice from '@/hooks/use-voice';

interface Props {
  onResult?: (text: string) => void;
  speakText?: string;
}

export function VoiceControl({ onResult, speakText }: Props) {
  const { supported, listening, transcript, start, stop, speak } = useVoice(onResult);

  if (!supported) {
    return (
      <div className="text-sm text-gray-500">Voice input not supported in this browser.</div>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <Button
        type="button"
        variant={listening ? 'destructive' : 'outline'}
        onClick={() => (listening ? stop() : start())}
        className="h-10 w-10 p-2 rounded-full"
        aria-pressed={listening}
        aria-label={listening ? 'Stop listening' : 'Start voice input'}
      >
        {listening ? <X className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
      </Button>

      <div className="flex-1">
        <div className="text-sm text-slate-700">{transcript || 'Say a destination...'}</div>
      </div>

      {speakText && (
        <Button
          type="button"
          variant="outline"
          onClick={() => speak(speakText)}
          className="h-10 px-3 rounded-xl"
        >
          <Volume className="h-4 w-4 mr-2" /> Read
        </Button>
      )}
    </div>
  );
}

export default VoiceControl;
