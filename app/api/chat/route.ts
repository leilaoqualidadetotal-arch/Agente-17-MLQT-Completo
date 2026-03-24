// @ts-nocheck
export const maxDuration = 60;

export async function POST(req: Request) {
  try {
    const { messages } = await req.json();
    console.log(">>> [API NATIVA] Iniciando chamada OpenAI...");

    const response = await fetch("https://api.openai.com/v1/chat/completions", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${process.env.OPENAI_API_KEY}`
      },
      body: JSON.stringify({
        model: "gpt-4o",
        messages: [
          { role: "system", content: "Você é o Agente 17 MLQT, o Guardião da Qualidade Total da RC Agropecuária. Especialista no 17º Mega Leilão (20/06/2025). Responda sempre em Português do Brasil." },
          ...messages.map(m => ({ role: m.role, content: m.content }))
        ],
        stream: true
      })
    });

    if (!response.ok) {
      const err = await response.text();
      throw new Error(`OpenAI Erro: ${response.status} - ${err}`);
    }

    // Retorna o stream puro da OpenAI. 
    // Como o nosso frontend manual espera o prefixo "0:", vamos ajustar o retorno.
    const reader = response.body.getReader();
    const encoder = new TextEncoder();
    const decoder = new TextDecoder();

    const stream = new ReadableStream({
      async start(controller) {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          
          const chunk = decoder.decode(value);
          const lines = chunk.split("\n").filter(line => line.trim() !== "");
          
          for (const line of lines) {
            if (line.includes("[DONE]")) break;
            if (line.startsWith("data: ")) {
              try {
                const data = JSON.parse(line.substring(6));
                const content = data.choices[0]?.delta?.content;
                if (content) {
                  // Formato que o nosso ChatClient manual entende (0:"texto")
                  controller.enqueue(encoder.encode(`0:${JSON.stringify(content)}\n`));
                }
              } catch (e) {
                // Ignore parsing errors of partial chunks
              }
            }
          }
        }
        controller.close();
      }
    });

    return new Response(stream, {
      headers: { "Content-Type": "text/plain; charset=utf-8" }
    });

  } catch (error) {
    console.error(">>> [API NATIVA ERROR]:", error);
    return new Response(JSON.stringify({ error: error.message }), { status: 500 });
  }
}
