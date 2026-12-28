import {useEffect, useRef, useState} from 'react';
import {Mic, PhoneOff} from 'lucide-react';

export function LiveVoice({delegate, model, signIn, busy}: {
  model: string; delegate: (question: string) => Promise<string>; signIn: () => void; busy: boolean;
}) {
  const consent = useRef<HTMLDialogElement>(null);
  const current = useRef(delegate);
  current.current = delegate;
  const [status, setStatus] = useState('');
  const [active, setActive] = useState(false);
  const [needsSignIn, setNeedsSignIn] = useState(false);
  useEffect(() => { if (busy) setNeedsSignIn(false); }, [busy]);
  const stop = useRef<(() => void) | null>(null);
  useEffect(() => {
    const end = () => stop.current?.();
    const reset = () => { end(); setNeedsSignIn(false); };
    window.addEventListener('pagehide', end);
    document.addEventListener('figurecheck-ai-identity-changed', reset);
    return () => {
      window.removeEventListener('pagehide', end);
      document.removeEventListener('figurecheck-ai-identity-changed', reset);
      end();
    };
  }, []);

  async function start() {
    consent.current?.close();
    if (stop.current) return;
    const controller = new AbortController();
    const audio = new Audio();
    let peer: RTCPeerConnection | undefined;
    let stream: MediaStream | undefined;
    let timer: number;
    function end(message = '') {
      if (controller.signal.aborted) return;
      controller.abort();
      clearTimeout(timer);
      stream?.getTracks().forEach(track => track.stop());
      peer?.close();
      audio.pause();
      audio.srcObject = null;
      stop.current = null;
      setActive(false);
      setStatus(message);
    }
    stop.current = () => end();
    setActive(true);
    setStatus('Connecting…');
    const fail = () => end('Voice unavailable. Try text chat.');
    timer = window.setTimeout(fail, 35000);
    try {
      const token = await window.figurecheckAiIdentity?.token();
      if (controller.signal.aborted) return;
      if (!token) { end(); setNeedsSignIn(true); return; }
      const mic = await navigator.mediaDevices.getUserMedia({audio:true});
      if (controller.signal.aborted) { mic.getTracks().forEach(t => t.stop()); return; }
      stream = mic;
      const pc = peer = new RTCPeerConnection();
      const track = mic.getAudioTracks()[0];
      track.onended = fail;
      pc.addTrack(track, mic);
      pc.ontrack = e => {
        audio.srcObject = new MediaStream([e.track]);
        audio.play().catch(() => end('Allow audio playback and try again.'));
      };
      pc.onconnectionstatechange = () => {
        if (['failed','closed','disconnected'].includes(pc.connectionState)) fail();
      };
      const events = pc.createDataChannel('oai-events');
      events.onclose = () => end('Call ended.');
      const seen = new Set<string>();
      let spoken = '';
      events.onmessage = async e => {
        if (controller.signal.aborted) return;
        let event;
        try { event = JSON.parse(e.data); } catch { return; }
        const {type, delegation, delta} = event;
        if (type === 'session.input_transcript.delta' && typeof delta === 'string') {
          spoken = (spoken + delta).slice(-4001);
        }
        if (type === 'session.output_transcript.delta' && spoken && !/\s$/.test(spoken)) spoken += ' ';
        if (type === 'session.delegation.created' && delegation?.target === 'client' &&
            typeof delegation.id === 'string' && !seen.has(delegation.id)) {
          seen.add(delegation.id);
          const question = spoken.trim();
          spoken = '';
          const report = (content:string) => {
            if (!controller.signal.aborted && events.readyState === 'open')
              events.send(JSON.stringify({type:'session.commentary.append',delegation_id:delegation.id,content}));
          };
          if (!question || question.length > 4000) return report('Ask the user to repeat a shorter request.');
          report('Checking in FigureCheck. Ask the user to review any prompts in chat.');
          try { report(await current.current(question)); }
          catch { report('Could not complete that request. Check the chat.'); }
        }
        if (type === 'error' || type === 'session.ended') return end('Call ended.');
        if (type === 'session.started') {
          setStatus('Listening');
          clearTimeout(timer);
          timer = window.setTimeout(() => end('Call ended.'), 300000);
        }
      };
      await pc.setLocalDescription(await pc.createOffer());
      if (pc.iceGatheringState !== 'complete') await new Promise<void>(resolve => {
        pc.onicegatheringstatechange = () => { if (pc.iceGatheringState === 'complete') resolve(); };
        controller.signal.addEventListener('abort', () => resolve(), {once:true});
      });
      const response = await fetch('/help/live', {
        method:'POST', signal:controller.signal,
        headers:{'Content-Type':'application/json', Authorization:'Bearer ' + token},
        body:JSON.stringify({consent:true, sdp:pc.localDescription?.sdp})
      });
      if (response.status === 401) { end(); setNeedsSignIn(true); return; }
      if (response.status === 429) return end('Voice limit reached. Try later.');
      if (!response.ok) return fail();
      await pc.setRemoteDescription({type:'answer', sdp:(await response.json()).sdp});
    } catch (error) {
      if (error instanceof DOMException && error.name === 'NotAllowedError') end('Microphone access denied.');
      else fail();
    }
  }
  return <>
    <button type="button" title={active ? 'End call' : 'Start GPT-Live 1.2'}
      aria-label={active ? 'End call' : 'Start GPT-Live 1.2'} aria-pressed={active}
      disabled={busy && !active}
      onClick={async () => {
        if (active) return stop.current?.();
        setStatus('');
        const token = await window.figurecheckAiIdentity?.token().catch(() => '');
        setNeedsSignIn(!token);
        if (token && !consent.current?.open) consent.current?.showModal();
      }}>
      {active ? <PhoneOff size={18}/> : <Mic size={18}/>}
    </button>
    <dialog className="voice-consent" ref={consent} aria-labelledby="voice-title"
      onCancel={event=>event.stopPropagation()}>
      <Mic size={26}/>
      <h2 id="voice-title">Start voice chat?</h2>
      <p>GPT-Live 1.2 sends your microphone audio to OpenAI for up to five minutes. You can end the call at any time.</p>
      <p>For complex questions and graph requests, <strong>{model}</strong> can use your chat history and any table you approve sharing. Review changes before applying them.</p>
      <div>
        <button type="button" onClick={()=>consent.current?.close()}>Cancel</button>
        <button type="button" onClick={()=>void start()}>Start voice</button>
      </div>
    </dialog>
    {needsSignIn && !busy ? <small role="status" className="voice-sign-in">
      <button type="button" onClick={signIn}>Sign in to use voice</button>
    </small> : status && <small role="status">{status}</small>}
  </>;
}
