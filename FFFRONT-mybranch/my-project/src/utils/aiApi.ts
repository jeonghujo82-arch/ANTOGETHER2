export interface AiChatContext {
  user_num: number;
  calendar_num: number | string;
  now: string; // ISO string with timezone
  timezone: string;
}

export interface AiChatRequestBody {
  message: string;
  context: AiChatContext;
}

export interface AiChatResponseBody {
  type: 'chat';
  response: string;
  candidates: any[];
  meta: Record<string, any>;
}

export async function postAiChat(body: AiChatRequestBody): Promise<AiChatResponseBody> {
  const res = await fetch('http://localhost:5000/api/ai/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`AI Chat API error ${res.status}: ${text}`);
  }

  return res.json();
}





