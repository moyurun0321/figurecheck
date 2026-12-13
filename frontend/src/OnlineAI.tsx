import { useLayoutEffect, useRef, useState } from 'react';
import { Globe } from 'lucide-react';

const tabKey = 'figurecheck.windows.ai.v1';

function remember(handle:string) {
  // The opaque loopback handle is neither an account token nor a backend credential.
  try {
    if(handle)sessionStorage.setItem(tabKey,handle);
    else sessionStorage.removeItem(tabKey);
  } catch { /* Continue without restoring the connection on navigation. */ }
}

export function useOnlineAI(setShare:(v:boolean)=>void) {
  const [connected, setConnected] = useState('');
  const [connecting,setConnecting]=useState(false);
  const expires=useRef(0);
  function activate(handle:string,seconds:number) {
    expires.current=Date.now()+Math.min(1800,seconds)*1000;
    remember(handle);
    setConnected(handle);
  }
  useLayoutEffect(()=>{
    if (!document.body.hasAttribute('data-offline')) return;
    let handle;
    try {handle=sessionStorage.getItem(tabKey);} catch {return;}
    if (!handle)return;
    const saved=handle;
    const abort=new AbortController();
    setConnecting(true);
    void fetch('/offline/ai',{method:'POST',headers:{'Content-Type':'application/json'},
      signal:abort.signal,body:JSON.stringify({action:'status',connection:saved})})
      .then(res=>res.ok?res.json():null).then(result=>{
        if(abort.signal.aborted)return;
        if(result?.seconds>0)activate(saved,result.seconds);
        else remember('');
      }).catch(()=>{}).finally(()=>{if(!abort.signal.aborted)setConnecting(false);});
    return ()=>abort.abort();
  },[]);
  const [error,setError]=useState('');
  const [open,setOpen]=useState(false);
  const code=useRef<HTMLInputElement>(null);
  function disconnect() {
    const token=connected;
    remember('');setConnected('');setShare(false);setOpen(false);setError('');
    if(token)void fetch('/offline/ai',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({action:'disconnect',connection:token})}).catch(()=>{});
  }
  async function connect() {
    if(!code.current?.value.trim()) {setError('Paste the code from the website.');return;}
    setError('');setConnecting(true);
    try {
      const response=await fetch('/offline/ai',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({action:'connect',code:code.current.value.trim()})});
      const result=await response.json();
      if(!response.ok || !result.connection) throw Error(result.error || 'Request another code from the website.');
      activate(result.connection,result.seconds); setOpen(false);
    } catch(e) {setError(e instanceof Error?e.message:'Could not connect. Your graph stays offline.');}
    finally {setConnecting(false);}
  }
  useLayoutEffect(()=>{
    if(!connected)return;
    const onEnd=()=>{remember('');setConnected('');setShare(false);};
    const timeout=window.setTimeout(onEnd,Math.max(0,expires.current-Date.now()));
    window.addEventListener('figurecheck-disconnect',onEnd);
    return ()=>{window.clearTimeout(timeout);window.removeEventListener('figurecheck-disconnect',onEnd);};
  },[connected,setShare]);
  const connectionPanel=document.body.hasAttribute('data-offline') && <div className="help-connection">
    <button type="button" disabled={connecting} onClick={()=>connected?disconnect():setOpen(!open)}>
      <Globe size={16}/>{connected ? 'Online AI · Disconnect' : open ? 'Stay offline' : 'Connect online AI'}</button>
    {open && <>
      <p>For 30 minutes, send messages and attachments through FigureCheck to OpenAI. Sharing your table is optional.</p>
      <a target="_blank" rel="noopener noreferrer" href="https://figurecheck.app/app?connect=windows">Sign in and get a one-time code</a>
      <div><input aria-label="Pairing code" autoComplete="off" type="password" ref={code} placeholder="Paste code" maxLength={24}
        onKeyDown={e=>{if(e.key==='Enter' && !connecting)void connect();}}/>
      <button type="button" disabled={connecting} onClick={connect}>{connecting?'Connecting…':'Connect'}</button></div>
      {error && <small role="alert">{error}</small>}
    </>}
  </div>;
  return {connected,connectionPanel};
}
