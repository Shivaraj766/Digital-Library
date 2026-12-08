(async()=>{
 const origin=process.env.LIVE_API_BASE_URL || 'http://127.0.0.1:3000';
 const health=await (await fetch(origin+'/api/chitti/health')).json();console.log('Gateway health:',JSON.stringify({backendHealthy:health.backendHealthy,backendReady:health.backendReady,authenticated:health.authenticated}));
 const response=await fetch(origin+'/api/chitti/chat/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:'Reply with exactly one word: Ready.',mode:'general'}),signal:AbortSignal.timeout(90000)});
 console.log('Chat status:',response.status);const body=await response.text();const events=[...body.matchAll(/^event: (.+)$/gm)].map(m=>m[1]);console.log('Stream events:',JSON.stringify(events));
 if(response.status!==200||!events.includes('done')||events.includes('error')){console.log(body.slice(0,800));process.exitCode=1;return;}
 const cancel=new AbortController();const second=await fetch(origin+'/api/chitti/chat/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:'Explain arrays in detail with several examples.',mode:'general'}),signal:cancel.signal});
 const reader=second.body.getReader();await reader.read();cancel.abort();try{await reader.cancel();}catch{};
 console.log('Cancelled gateway stream after receiving a chunk.');
 await new Promise(resolve=>setTimeout(resolve,1000));
 const probe=await fetch(origin+'/api/chitti/chat/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:'Reply with one word: Ready.',mode:'general'}),signal:AbortSignal.timeout(90000)});
 const proof=await probe.text();console.log('Post-cancellation status:',probe.status,'terminal done:',proof.includes('event: done'));
 if(probe.status!==200||!proof.includes('event: done'))process.exitCode=1;
})().catch(e=>{console.error(e.message);process.exitCode=1;});
