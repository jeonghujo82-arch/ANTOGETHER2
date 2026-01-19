import { useState } from 'react';
import { Button } from './ui/button';
import { Card } from './ui/card';
import { Input } from './ui/input';
import { ScrollArea } from './ui/scroll-area';
import { Badge } from './ui/badge';
import { Send, User, Calendar, Clock, Bot, Plus, CheckCircle, XCircle } from 'lucide-react';
import { toast } from "sonner";
import antogetherLogo from '../assets/antogether-logo.svg';
import { postAiChat } from '../utils/aiApi';

interface CalendarItem { // eslint-disable-line @typescript-eslint/no-unused-vars
  id: string;
  name: string;
  color: string;
}

interface Event { // eslint-disable-line @typescript-eslint/no-unused-vars
  title: string;
  content: string;
  startDate: Date;
  endDate: Date;
  startTime: string;
  endTime: string;
  calendarId: string;
  color?: string;
  images?: string[];
}

interface AiChatContext { // eslint-disable-line @typescript-eslint/no-unused-vars
  user_num: number;
  calendar_num: string;
  now: string;
  timezone: string;
}

interface AiChatResponse {
  response: string;
}

interface AiEventData { // eslint-disable-line @typescript-eslint/no-unused-vars
  title: string;
  start_date: string;
  end_date: string;
  start_time?: string;
  end_time?: string;
  color?: string;
  calendar_id: string;
  user_num?: number;
}

// Event 인터페이스는 현재 컴포넌트 내에서 사용하지 않아 제거

interface Message {
  id: string;
  type: 'user' | 'bot';
  content: string;
  timestamp: Date;
  suggestedEvent?: {
    title: string;
    content: string;
    startDate: Date;
    endDate: Date;
    startTime: string;
    endTime: string;
    calendarId: string;
  };
  suggestedEvents?: Array<{
    title: string;
    content: string;
    startDate: Date;
    endDate: Date;
    startTime: string;
    endTime: string;
    calendarId: string;
  }>;
  isProcessing?: boolean;
}

interface ChatBotProps {
  currentCalendarId?: string;
  calendars?: Array<{
    id: string;
    name: string;
    color: string;
  }>;
  onAddEvent?: (eventData: {
    title: string;
    content: string;
    startDate: Date;
    endDate: Date;
    startTime: string;
    endTime: string;
    color: string;
    images?: string[];
  }) => void;
}

export function ChatBot({ currentCalendarId, calendars = [], onAddEvent }: ChatBotProps) {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      type: 'bot',
      content: '안녕하세요! 저는 antogether의 AI 일정 관리 도우미입니다. \n\n자연스럽게 말씀해주시면 자동으로 일정을 분석하고 캘린더에 추가해드릴게요!\n\n예시:\n• "내일 오후 8시에 게임 스트리밍"\n• "다음 주 화요일부터 금요일까지 운동"\n• "12월 25일 크리스마스 파티 준비"',
      timestamp: new Date()
    }
  ]);
  const [inputMessage, setInputMessage] = useState('');
  const [isTyping, setIsTyping] = useState(false);

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString('ko-KR', { 
      hour: '2-digit', 
      minute: '2-digit',
      hour12: false 
    });
  };

  const formatDate = (date: Date) => {
    return date.toLocaleDateString('ko-KR', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      weekday: 'short'
    });
  };

  // (이전) JSON pretty-print 함수는 더 이상 사용하지 않음

  // AI 응답에서 일정 필드 추출
  const extractEventFromAiResponse = (raw: string): Message['suggestedEvent'] | null => {
    const parseDateSafe = (val: unknown): Date | undefined => {
      if (!val) return undefined;
      if (val instanceof Date && !isNaN(val.getTime())) return val;
      let s = String(val).trim();
      s = s.replace(/[./]/g, '-').replace(/\s+/g, '');
      const m = s.match(/(\d{4})-(\d{1,2})-(\d{1,2})/);
      if (m) {
        const y = Number(m[1]);
        const mo = Number(m[2]);
        const d = Number(m[3]);
        const dt = new Date(y, mo - 1, d);
        if (!isNaN(dt.getTime())) return dt;
      }
      const dt2 = new Date(s);
      return isNaN(dt2.getTime()) ? undefined : dt2;
    };
    const deepGet = (obj: Record<string, unknown>, key: string): any => {
      if (!obj || typeof obj !== 'object') return undefined;
      if (Object.prototype.hasOwnProperty.call(obj, key)) return obj[key] as unknown;
      for (const k of Object.keys(obj)) {
        const found = deepGet(obj[k] as Record<string, unknown>, key);
        if (found !== undefined) return found;
      }
      return undefined;
    };
    try {
      const obj = JSON.parse(raw);
      const title: string | undefined = deepGet(obj, 'title');
      const start = deepGet(obj, 'start_date');
      const end = deepGet(obj, 'end_date') || start;
      const startTime = deepGet(obj, 'start_time') || '09:00';
      const endTime = deepGet(obj, 'end_time') || '10:00';

      if (title && start) {
        const startDate = parseDateSafe(start);
        const endDate = parseDateSafe(end || start) || startDate;
        return {
          title,
          content: '',
          startDate: startDate || new Date(),
          endDate: endDate || (startDate || new Date()),
          startTime,
          endTime,
          calendarId: currentCalendarId || '1'
        };
      }
    } catch {
      // raw가 순수 텍스트인 경우 라인 파싱
      const getVal = (label: string) => {
        const m = raw.match(new RegExp(`${label}\\s*[:：]\\s*(.*)`));
        return m ? m[1].trim() : '';
      };
      const start = getVal('시작일');
      const end = getVal('종료일');
      const title = getVal('일정 제목');
      if (title && start) {
        const startDate = parseDateSafe(start);
        const endDate = parseDateSafe(end || start) || startDate;
        return {
          title,
          content: '',
          startDate: startDate || new Date(),
          endDate: endDate || (startDate || new Date()),
          startTime: '09:00',
          endTime: '10:00',
          calendarId: currentCalendarId || '1'
        };
      }
    }
    return null;
  };

  // 크롤링(리스트성) 응답 감지: JSON이 배열이거나, 중첩 객체 내에 일정 배열이 존재
  const isCrawlListResponse = (raw: string): boolean => {
    try {
      const obj: unknown = JSON.parse(raw);
      const hasEventFields = (o: Record<string, unknown>) => o && typeof o === 'object' && ('title' in o) && ('start_date' in o || 'startDate' in o || 'start' in o);
      const findEventArray = (o: Record<string, unknown>): unknown[] | null => {
        if (!o || typeof o !== 'object') return null;
        if (Array.isArray(o)) {
          const ok = o.filter(hasEventFields);
          return ok.length >= 2 ? ok : null;
        }
        for (const k of Object.keys(o)) {
          const v = o[k] as Record<string, unknown>;
          const found = findEventArray(v);
          if (found) return found;
        }
        return null;
      };
      if (Array.isArray(obj)) return (obj.filter(hasEventFields).length >= 2);
      return !!findEventArray(obj);
    } catch {
      return false;
    }
  };

  // 여러 일정 후보 추출 (크롤링 응답 전용)
  const extractMultipleEvents = (raw: string): Array<NonNullable<Message['suggestedEvent']>> => {
    const results: Array<NonNullable<Message['suggestedEvent']>> = [];
    const parseDateSafe = (val: unknown): Date | undefined => {
      if (!val) return undefined;
      let s = String(val).trim();
      s = s.replace(/[./]/g, '-').replace(/\s+/g, '');
      const m = s.match(/(\d{4})-(\d{1,2})-(\d{1,2})/);
      if (m) {
        const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
        if (!isNaN(d.getTime())) return d;
      }
      const d2 = new Date(s);
      return isNaN(d2.getTime()) ? undefined : d2;
    };
    const deepArray = (obj: Record<string, unknown>): unknown[] => {
      if (!obj || typeof obj !== 'object') return [];
      if (Array.isArray(obj)) return obj;
      for (const k of Object.keys(obj)) {
        const v = (obj as Record<string, unknown>)[k];
        if (Array.isArray(v)) return v;
      }
      for (const k of Object.keys(obj)) {
        const arr = deepArray((obj as Record<string, unknown>)[k]);
        if (arr.length) return arr;
      }
      return [];
    };

    try {
      const obj = JSON.parse(raw);
      const arr = Array.isArray(obj) ? obj : deepArray(obj);
      for (const it of arr as Record<string, unknown>[]) {
        if (!it || typeof it !== 'object') continue;
        const title = it.title;
        const s = it.start_date || it.startDate || it.start;
        const e = it.end_date || it.endDate || it.end || s;
        if (title && s) {
          const sd = parseDateSafe(s);
          const ed = parseDateSafe(e) || sd;
          if (sd) {
            results.push({
              title,
              content: '',
              startDate: sd,
              endDate: ed || sd,
              startTime: '09:00',
              endTime: '10:00',
              calendarId: currentCalendarId || '1'
            });
          }
        }
      }
    } catch {
      // 텍스트는 다중 처리 생략
    }
    return results;
  };

  // 이전 로컬 파싱 함수는 API 연동으로 대체되어 제거

  const handleSendMessage = async () => {
    if (!inputMessage.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: inputMessage,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    const currentInput = inputMessage;
    setInputMessage('');
    setIsTyping(true);

    try {
      // 일정 분석 중 메시지 추가
      const processingMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'bot',
        content: '메시지를 분석하고 있습니다... 🔍',
        timestamp: new Date(),
        isProcessing: true
      };

      setMessages(prev => [...prev, processingMessage]);

      // 백엔드 AI 호출
      const savedUser = localStorage.getItem('user');
      const user = savedUser ? JSON.parse(savedUser) : null;
      const userNum = user?.user_num ?? 0;
      const calendarNum = currentCalendarId ?? '';

      const now = new Date();
      const nowIsoKst = new Date(now.getTime() - (now.getTimezoneOffset() * 60000)).toISOString();

      const aiRes: AiChatResponse = await postAiChat({
        message: currentInput,
        context: {
          user_num: userNum,
          calendar_num: calendarNum,
          now: nowIsoKst,
          timezone: 'Asia/Seoul'
        }
      });

      setMessages(prev => prev.filter(msg => !msg.isProcessing));

      // 응답을 지정된 형식으로 표시 + 제안 카드
      const multiMode = isCrawlListResponse(aiRes.response || '');
      const multi = multiMode ? extractMultipleEvents(aiRes.response || '') : [];
      const suggested = multi.length > 0 ? null : extractEventFromAiResponse(aiRes.response || '');
      const prettyText = (() => {
        const buildLines = (start?: Date, end?: Date, title?: string): string | null => {
          const hasDate = !!(start || end);
          const hasTitle = !!(title && title.trim().length > 0);
          if (!hasDate && !hasTitle) return null; // 일정 의도 없음 → 포맷하지 않음
          const sd = start ? `${start.getFullYear()}-${String(start.getMonth()+1).padStart(2,'0')}-${String(start.getDate()).padStart(2,'0')}` : '';
          const ed = end ? `${end.getFullYear()}-${String(end.getMonth()+1).padStart(2,'0')}-${String(end.getDate()).padStart(2,'0')}` : '';
          return `시작일:${sd}\n종료일:${ed}\n일정 제목:${title || ''}`;
        };

        if (suggested) {
          return buildLines(suggested.startDate, suggested.endDate, suggested.title) || (aiRes.response || '');
        }
        if (multi.length > 0) {
          return '여러 일정이 감지되었습니다. 아래에서 원하는 일정을 선택하세요.';
        }

        // 제안이 없더라도 JSON에서 최대한 필드 추출 후 네 줄로 표시
        try {
          const obj: Record<string, unknown> = JSON.parse(aiRes.response || '{}');
          const deepGet = (o: Record<string, unknown>, key: string): unknown => {
            if (!o || typeof o !== 'object') return undefined;
            if (Object.prototype.hasOwnProperty.call(o, key)) return (o as Record<string, unknown>)[key];
            for (const k of Object.keys(o)) { const f = deepGet((o as Record<string, unknown>)[k], key); if (f !== undefined) return f; }
            return undefined;
          };
          const title = deepGet(obj, 'title') || '';
          const sVal = deepGet(obj, 'start_date');
          const eVal = deepGet(obj, 'end_date');
          const normalize = (val: unknown) => {
            if (!val) return undefined;
            let s = String(val).trim();
            s = s.replace(/[./]/g, '-').replace(/\s+/g, '');
            const m = s.match(/(\d{4})-(\d{1,2})-(\d{1,2})/);
            if (m) return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
            const d = new Date(s);
            return isNaN(d.getTime()) ? undefined : d;
          };
          const sDate = normalize(sVal);
          const eDate = normalize(eVal) || sDate;
          return buildLines(sDate, eDate, title) || (aiRes.response || '');
        } catch {
          // 텍스트인 경우 라벨 파싱
          const getVal = (label: string) => {
            const m = (aiRes.response || '').match(new RegExp(`${label}\s*[:：]\s*(.*)`));
            return m ? m[1].trim() : '';
          };
          const start = getVal('시작일');
          const end = getVal('종료일');
          const title = getVal('일정 제목');
          const normalize = (val: unknown) => {
            if (!val) return undefined;
            let s = String(val).trim();
            s = s.replace(/[./]/g, '-').replace(/\s+/g, '');
            const m = s.match(/(\d{4})-(\d{1,2})-(\d{1,2})/);
            if (m) return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
            const d = new Date(s);
            return isNaN(d.getTime()) ? undefined : d;
          };
          const sDate = normalize(start);
          const eDate = normalize(end) || sDate;
          return buildLines(sDate, eDate, title) || (aiRes.response || '');
        }
      })();

      const botMessage: Message = {
        id: (Date.now() + 2).toString(),
        type: 'bot',
        content: (suggested || multi.length > 0) ? `${prettyText}\n\n위 일정으로 추가하시겠습니까?` : prettyText,
        timestamp: new Date(),
        suggestedEvent: suggested || undefined,
        suggestedEvents: multi.length > 0 ? multi : undefined
      };

      setMessages(prev => [...prev, botMessage]);
    } catch (error) {
      console.error('Error processing message:', error);
      
      setMessages(prev => prev.filter(msg => !msg.isProcessing));
      
      const errorMessage: Message = {
        id: (Date.now() + 3).toString(),
        type: 'bot',
        content: '일정 처리 중 오류가 발생했습니다. 다시 시도해주세요.',
        timestamp: new Date()
      };

      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsTyping(false);
    }
  };

  const handleAddEvent = (suggestedEvent: Message['suggestedEvent']) => {
    if (!suggestedEvent || !onAddEvent) return;

    try {
      onAddEvent({
        title: suggestedEvent.title,
        content: suggestedEvent.content,
        startDate: suggestedEvent.startDate,
        endDate: suggestedEvent.endDate,
        startTime: suggestedEvent.startTime,
        endTime: suggestedEvent.endTime,
        color: '#8B5CF6' // 기본 보라색 설정
      });

      const confirmMessage: Message = {
        id: Date.now().toString(),
        type: 'bot',
        content: `✅ "${suggestedEvent.title}" 일정이 성공적으로 추가되었습니다!\n\n다른 일정도 추가하시겠습니까?`,
        timestamp: new Date()
      };

      setMessages(prev => [...prev, confirmMessage]);
      toast.success('일정이 추가되었습니다!');
    } catch (error) {
      console.error('Error adding event:', error);
      toast.error('일정 추가 중 오류가 발생했습니다.');
    }
  };

  const handleRejectEvent = () => {
    const rejectMessage: Message = {
      id: Date.now().toString(),
      type: 'bot',
      content: '알겠습니다. 다른 일정을 말씀해주시거나 기존 내용을 수정해서 다시 알려주세요.',
      timestamp: new Date()
    };

    setMessages(prev => [...prev, rejectMessage]);
  };

  const currentCalendar = calendars.find(cal => cal.id === currentCalendarId);

  return (
    <div className="w-full h-full bg-background flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-border">
        <div className="flex items-center space-x-3">
          <div className="w-8 h-8 bg-accent rounded-full flex items-center justify-center border border-border overflow-hidden">
            <img 
              src={antogetherLogo} 
              alt="AI 도우미" 
              className="w-6 h-6 object-contain"
            />
          </div>
          <div>
            <h3 className="text-white">AI 일정 도우미</h3>
            {currentCalendar && (
              <p className="text-xs text-muted-foreground">
                {currentCalendar.name}에 추가
              </p>
            )}
          </div>
        </div>
        <Button variant="outline" size="sm" className="bg-muted text-muted-foreground border-border">
          New
        </Button>
      </div>

      {/* Chat Messages */}
      <ScrollArea className="flex-1 p-4">
        <div className="space-y-4">
          {messages.map((message) => (
            <div key={message.id} className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[85%] ${message.type === 'user' ? 'order-2' : 'order-1'}`}>
                <div className={`flex items-center space-x-2 mb-1 ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                  {message.type === 'bot' && (
                    <Bot className="h-4 w-4 text-primary" />
                  )}
                  <span className="text-xs text-muted-foreground">
                    {formatTime(message.timestamp)}
                  </span>
                  {message.type === 'user' && <User className="h-4 w-4 text-primary" />}
                </div>
                
                <Card className={`p-3 ${message.type === 'user' ? 'bg-primary text-primary-foreground' : 'bg-card text-card-foreground'}`}>
                  <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                  
                  {/* 제안된 일정 표시 */}
                  {message.suggestedEvent && (
                    <div className="mt-4 p-4 bg-muted rounded-lg border space-y-3">
                      <div className="flex items-start space-x-2">
                        <Calendar className="h-5 w-5 text-primary mt-0.5" />
                        <div className="flex-1 space-y-2">
                          <h4 className="font-medium text-foreground">{message.suggestedEvent.title}</h4>
                          <p className="text-sm text-muted-foreground">{message.suggestedEvent.content}</p>
                          
                          <div className="grid grid-cols-1 gap-2 text-sm">
                            <div className="flex items-center space-x-2">
                              <Calendar className="h-4 w-4 text-muted-foreground" />
                              <span className="text-muted-foreground">
                                {message.suggestedEvent.startDate.toDateString() === message.suggestedEvent.endDate.toDateString() 
                                  ? formatDate(message.suggestedEvent.startDate)
                                  : `${formatDate(message.suggestedEvent.startDate)} ~ ${formatDate(message.suggestedEvent.endDate)}`
                                }
                              </span>
                            </div>
                            <div className="flex items-center space-x-2">
                              <Clock className="h-4 w-4 text-muted-foreground" />
                              <span className="text-muted-foreground">
                                {message.suggestedEvent.startTime} ~ {message.suggestedEvent.endTime}
                              </span>
                            </div>
                          </div>

                          {currentCalendar && (
                            <Badge variant="secondary" className="text-xs">
                              {currentCalendar.name}
                            </Badge>
                          )}
                        </div>
                      </div>
                      
                      <div className="flex space-x-2 pt-2">
                        <Button 
                          onClick={() => handleAddEvent(message.suggestedEvent)}
                          className="bg-white text-black hover:bg-gray-200 flex-1"
                          size="sm"
                        >
                          <CheckCircle className="h-4 w-4 mr-2" />
                          일정 추가
                        </Button>
                        <Button 
                          variant="outline" 
                          onClick={handleRejectEvent}
                          className="border-border text-muted-foreground hover:bg-muted flex-1"
                          size="sm"
                        >
                          <XCircle className="h-4 w-4 mr-2" />
                          다시 입력
                        </Button>
                      </div>
                    </div>
                  )}
                  {/* 네이버 크롤링: 여러 후보 일정 선택 */}
                  {message.suggestedEvents && message.suggestedEvents.length > 0 && (
                    <div className="mt-4 p-4 bg-muted rounded-lg border space-y-3">
                      <div className="space-y-2">
                        {message.suggestedEvents.map((ev, idx) => (
                          <div key={idx} className="p-3 bg-background rounded-md border">
                            <div className="flex items-center justify-between">
                              <div className="text-sm">
                                <div className="font-medium">{ev.title}</div>
                                <div className="text-muted-foreground text-xs mt-1">
                                  {formatDate(ev.startDate)} ~ {formatDate(ev.endDate)}
                                </div>
                              </div>
                              <Button 
                                size="sm"
                                className="bg-white text-black hover:bg-gray-200"
                                onClick={() => handleAddEvent(ev)}
                              >
                                선택
                              </Button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </Card>
              </div>
            </div>
          ))}
          
          {/* 타이핑 인디케이터 */}
          {isTyping && (
            <div className="flex justify-start">
              <div className="flex items-center space-x-2">
                <Bot className="h-4 w-4 text-primary" />
                <Card className="p-3 bg-card">
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-primary rounded-full animate-bounce"></div>
                    <div className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                    <div className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                  </div>
                </Card>
              </div>
            </div>
          )}
        </div>
      </ScrollArea>

      {/* Bottom Input */}
      <div className="p-4">
        {!currentCalendarId && (
          <div className="mb-3 p-3 bg-yellow-500/10 border border-yellow-500/20 rounded-lg">
            <p className="text-yellow-600 text-sm">
              ⚠️ 캘린더를 선택해야 일정을 추가할 수 있습니다.
            </p>
          </div>
        )}
        
        <div className="bg-black rounded-full flex items-center space-x-3 px-4 py-3 border border-gray-700">
          <Plus className="h-5 w-5 text-white flex-shrink-0" />
          <Input
            placeholder="자연스럽게 일정을 말씀해주세요..."
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && !e.shiftKey && handleSendMessage()}
            className="bg-transparent border-0 text-white placeholder:text-gray-400 focus-visible:ring-0 focus-visible:ring-offset-0 text-sm"
            disabled={!currentCalendarId || isTyping}
          />
          <Button 
            onClick={handleSendMessage} 
            size="sm" 
            className="bg-white text-black hover:bg-gray-200 rounded-full h-8 w-8 p-0 flex-shrink-0"
            disabled={!currentCalendarId || isTyping || !inputMessage.trim()}
          >
            <Send className="h-4 w-4" />
          </Button>
        </div>
        
        <p className="text-xs text-muted-foreground mt-2 text-center">
          "내일 오후 8시 게임", "다음 주 화요일 미팅" 등 자연스럽게 말해보세요
        </p>
      </div>
    </div>
  );
}