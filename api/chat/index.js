module.exports = async function(context, req) {
  const extra = req.params.path || '';
  const routes = new Set(['', 'status', 'result']);
  if (!routes.has(extra) || (req.method === 'POST' && extra !== '')) {
    context.res = {status:404,body:{error:'Ruta no disponible.'}}; return;
  }
  const base = process.env.TACNA_CHAT_URL, token = process.env.TACNA_CHAT_TOKEN;
  if (!base || !token) { context.res={status:503,body:{error:'Asistente pendiente de configuración.'}}; return; }
  const url = new URL('/api/chat'+(extra ? '/'+extra : ''),base);
  if (extra==='result') url.searchParams.set('id',String(req.query.id || ''));
  const body = req.method==='POST' ? JSON.stringify(req.body) : undefined;
  if (body && Buffer.byteLength(body)>16384) { context.res={status:413,body:{error:'Pregunta demasiado extensa.'}}; return; }
  try {
    const response=await fetch(url,{method:req.method,headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body,signal:AbortSignal.timeout(6000),redirect:'error'});
    const text=await response.text();
    let result;
    try { result=JSON.parse(text); } catch { throw new Error('Backend unavailable'); }
    context.res={status:response.status,headers:{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store'},body:result};
  } catch {
    context.res={status:503,headers:{'Retry-After':'5'},body:{error:'El asistente está iniciando. Inténtalo nuevamente en unos segundos.',warming:true}};
  }
};
