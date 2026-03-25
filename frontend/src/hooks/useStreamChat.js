import { useState, useRef, useCallback } from 'react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

export function useStreamChat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const [uploadingFile, setUploadingFile] = useState(false);
  const abortRef = useRef(null);
  const saveTimeoutRef = useRef(null);

  const saveConversation = useCallback(async (msgs, convId) => {
    if (msgs.length === 0) return;
    try {
      const payload = { messages: msgs.map(m => ({ role: m.role, content: m.content, tools: m.tools })) };
      if (convId) payload.id = convId;
      const res = await fetch(`${BACKEND_URL}/api/conversations`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (data.id && !convId) setConversationId(data.id);
      return data.id || convId;
    } catch (e) { /* silent */ }
  }, []);

  const debouncedSave = useCallback((msgs, convId) => {
    if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current);
    saveTimeoutRef.current = setTimeout(() => saveConversation(msgs, convId), 1500);
  }, [saveConversation]);

  const sendMessage = useCallback(async (text) => {
    const messageText = text || input;
    if (!messageText.trim() || isStreaming) return;

    const userMsg = { role: 'user', content: messageText, id: Date.now() };
    const assistantMsg = { role: 'assistant', content: '', tools: [], id: Date.now() + 1 };
    setMessages(prev => [...prev, userMsg, assistantMsg]);
    setInput('');
    setIsStreaming(true);

    const allMessages = [...messages, userMsg].map(m => ({ role: m.role, content: m.content }));

    try {
      abortRef.current = new AbortController();
      const response = await fetch(`${BACKEND_URL}/api/chat`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: allMessages }), signal: abortRef.current.signal,
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          try {
            const data = JSON.parse(line.slice(6));
            if (data.type === 'text') {
              setMessages(prev => { const u = [...prev]; u[u.length-1] = {...u[u.length-1], content: u[u.length-1].content + data.content}; return u; });
            }
            if (data.type === 'tool_start') {
              setMessages(prev => { const u = [...prev]; const l = u[u.length-1]; u[u.length-1] = {...l, tools: [...(l.tools||[]), {name:data.tool, args:data.args, status:'running'}]}; return u; });
            }
            if (data.type === 'tool_end') {
              setMessages(prev => { const u = [...prev]; const l = u[u.length-1]; u[u.length-1] = {...l, tools: (l.tools||[]).map(t => t.name===data.tool && t.status==='running' ? {...t,status:'done'} : t)}; return u; });
            }
            if (data.type === 'error') {
              setMessages(prev => { const u = [...prev]; u[u.length-1] = {...u[u.length-1], content: u[u.length-1].content || `Erro: ${data.message}`, error: true}; return u; });
            }
          } catch (e) { /* ignore */ }
        }
      }
      setMessages(prev => { debouncedSave(prev, conversationId); return prev; });
    } catch (e) {
      if (e.name !== 'AbortError') {
        setMessages(prev => { const u = [...prev]; if (u.length>0 && u[u.length-1]?.role==='assistant') { u[u.length-1] = {...u[u.length-1], content:'Erro de conexao. Tente novamente.', error:true}; } return u; });
      }
    } finally { setIsStreaming(false); }
  }, [input, isStreaming, messages, conversationId, debouncedSave]);

  const resetChat = useCallback(() => {
    if (abortRef.current) abortRef.current.abort();
    setMessages([]); setInput(''); setIsStreaming(false); setConversationId(null);
  }, []);

  const loadConversation = useCallback(async (convId) => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/conversations/${convId}`);
      const data = await res.json();
      if (data.messages) {
        setMessages(data.messages.map((m, i) => ({ ...m, id: Date.now() + i })));
        setConversationId(convId);
      }
    } catch (e) { /* silent */ }
  }, []);

  const uploadFile = useCallback(async (file) => {
    setUploadingFile(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await fetch(`${BACKEND_URL}/api/upload`, { method: 'POST', body: formData });
      const data = await res.json();

      if (data.error) {
        setMessages(prev => [...prev, { role: 'assistant', content: `Erro ao processar arquivo: ${data.error}`, error: true, id: Date.now() }]);
        return;
      }

      const fileContext = `[Arquivo enviado: ${data.filename} (${data.chars} caracteres)]\n\nConteudo extraido:\n${data.text}`;
      const truncatedDisplay = data.text.length > 300 ? data.text.slice(0, 300) + '...' : data.text;
      const userMsg = { role: 'user', content: `Analise este arquivo que enviei: **${file.name}**\n\n\`\`\`\n${truncatedDisplay}\n\`\`\``, id: Date.now() };
      setMessages(prev => [...prev, userMsg]);

      await sendMessage(`DOCUMENTO RECEBIDO: "${file.name}" (${data.chars} caracteres)

INSTRUCOES DE PROCESSAMENTO AUTOMATICO:
1. Identifique o TIPO do documento (fechamento de leilao, catalogo, planilha, lista de contatos, etc.)
2. Salve na memoria com saveMemory usando a categoria adequada
3. Se contem dados de compradores/leilao: processe CADA comprador com updateBuyerDossier
4. Se contem dados de mercado/genetica/financeiro: salve na memoria
5. Ao final, relatorio: compradores criados, atualizados, e proximos passos

CONTEUDO COMPLETO:
${fileContext}`);
    } catch (e) {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Erro ao fazer upload do arquivo.', error: true, id: Date.now() }]);
    } finally {
      setUploadingFile(false);
    }
  }, [sendMessage]);

  return { messages, input, setInput, sendMessage, isStreaming, resetChat, conversationId, loadConversation, uploadFile, uploadingFile };
}
