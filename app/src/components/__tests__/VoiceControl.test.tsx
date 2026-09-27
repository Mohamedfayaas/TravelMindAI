import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, beforeEach } from 'vitest';
import VoiceControl from '../VoiceControl';

class MockRecognition {
  lang = 'en-US';
  interimResults = false;
  maxAlternatives = 1;
  onresult: any = null;
  onend: any = null;
  onerror: any = null;
  start() {
    // simulate async result
    setTimeout(() => {
      if (this.onresult) {
        this.onresult({ results: [[{ transcript: 'Paris, France' }]] });
      }
      if (this.onend) this.onend();
    }, 10);
  }
  stop() {
    if (this.onend) this.onend();
  }
}

beforeEach(() => {
  // prefer globalThis to avoid environment differences
  // @ts-ignore
  globalThis.SpeechRecognition = MockRecognition;
  // @ts-ignore
  globalThis.webkitSpeechRecognition = MockRecognition;
  // mock speechSynthesis to avoid errors
  // @ts-ignore
  globalThis.speechSynthesis = { speak: () => {}, cancel: () => {} };
});

describe('VoiceControl', () => {
  it('starts listening and displays transcript', async () => {
    render(<VoiceControl />);
    const btn = screen.getByRole('button', { name: /start voice input|stop listening/i });
    fireEvent.click(btn);

    await waitFor(() => expect(screen.getByText(/Paris, France/)).toBeTruthy(), { timeout: 1000 });
  });
});
