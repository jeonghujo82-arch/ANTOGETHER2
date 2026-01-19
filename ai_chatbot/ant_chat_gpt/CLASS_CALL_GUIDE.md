# Ant Chat GPT - 클래스 호출 방식 백엔드 통합 가이드

## 개요
이 가이드는 백엔드에서 Ant Chat GPT 클래스를 직접 호출하여 사용하는 방법을 설명합니다.

## 연결 방법

### 1. 폴더 구조 설정

```
your_backend_project/
├── your_backend/
│   ├── views.py
│   ├── services.py
│   └── ...
├── ant_chat_gpt/          # 이 폴더를 백엔드 프로젝트에 복사
│   ├── detector.py
│   ├── gpt_mediator.py
│   ├── gpt_extractor/
│   └── gpt_search/
└── ...
```

### 2. 경로 설정 방법

#### 방법 A: sys.path.append 사용
```python
import sys
import os

# ant_chat_gpt 폴더 경로 추가
ant_chat_path = "/absolute/path/to/ant_chat_gpt"
sys.path.append(ant_chat_path)

# 또는 상대 경로
ant_chat_path = os.path.join(os.path.dirname(__file__), '..', 'ant_chat_gpt')
sys.path.append(ant_chat_path)

# 이제 클래스들을 import할 수 있습니다
from detector import GPTDateDetector, generate_simple_reply
from gpt_mediator import run_datapcr
```

#### 방법 B: 환경 변수 PYTHONPATH 설정
```bash
# Linux/Mac
export PYTHONPATH="/path/to/ant_chat_gpt:$PYTHONPATH"

# Windows
set PYTHONPATH=C:\path\to\ant_chat_gpt;%PYTHONPATH%
```

### 3. 기본 사용법

```python
# 1. 클래스 import
from detector import GPTDateDetector, generate_simple_reply
from gpt_mediator import run_datapcr

# 2. 인스턴스 생성
detector = GPTDateDetector()
conversation_history = []

# 3. 메시지 처리
message = "내일 오후 3시에 회의가 있어요"

# 일정 포함 여부 확인
has_schedule, tokens = detector.has_date(message)

if has_schedule:
    # 일정 처리
    schedule_data = run_datapcr(message, is_file=False)
    print("일정 데이터:", schedule_data)
else:
    # 일반 대화
    reply = generate_simple_reply(message, conversation_history)
    print("GPT 응답:", reply)
```

## 백엔드별 구현 예시

### Django 백엔드

#### services.py
```python
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'ant_chat_gpt'))

from detector import GPTDateDetector, generate_simple_reply
from gpt_mediator import run_datapcr

class ChatService:
    def __init__(self):
        self.detector = GPTDateDetector()
        self.user_conversations = {}
    
    def process_message(self, message: str, user_id: str):
        # 사용자별 대화 기록 관리
        if user_id not in self.user_conversations:
            self.user_conversations[user_id] = []
        
        # 일정 포함 여부 확인
        has_schedule, tokens = self.detector.has_date(message)
        
        if has_schedule:
            schedule_data = run_datapcr(message, is_file=False)
            return {
                "type": "schedule",
                "data": schedule_data,
                "tokens": tokens
            }
        else:
            reply = generate_simple_reply(message, self.user_conversations[user_id])
            return {
                "type": "conversation",
                "reply": reply,
                "tokens": tokens
            }
```

#### views.py
```python
from django.http import JsonResponse
from .services import ChatService

chat_service = ChatService()

def process_message(request):
    if request.method == 'POST':
        message = request.POST.get('message', '')
        user_id = request.POST.get('user_id', 'anonymous')
        
        result = chat_service.process_message(message, user_id)
        return JsonResponse(result)
```

### Flask 백엔드

#### app.py
```python
from flask import Flask, request, jsonify
import sys
import os

# ant_chat_gpt 경로 추가
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'ant_chat_gpt'))

from detector import GPTDateDetector, generate_simple_reply
from gpt_mediator import run_datapcr

app = Flask(__name__)

class FlaskChatService:
    def __init__(self):
        self.detector = GPTDateDetector()
        self.user_conversations = {}
    
    def process_message(self, message: str, user_id: str):
        if user_id not in self.user_conversations:
            self.user_conversations[user_id] = []
        
        has_schedule, tokens = self.detector.has_date(message)
        
        if has_schedule:
            schedule_data = run_datapcr(message, is_file=False)
            return {
                "type": "schedule",
                "data": schedule_data,
                "tokens": tokens
            }
        else:
            reply = generate_simple_reply(message, self.user_conversations[user_id])
            return {
                "type": "conversation",
                "reply": reply,
                "tokens": tokens
            }

chat_service = FlaskChatService()

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json()
    message = data.get('message', '')
    user_id = data.get('user_id', 'anonymous')
    
    result = chat_service.process_message(message, user_id)
    return jsonify(result)

if __name__ == '__main__':
    app.run(debug=True)
```

## 주의사항

### 1. 환경 변수 설정
```bash
# .env 파일에 OpenAI API 키 설정
OPENAI_API_KEY=your_openai_api_key_here
```

### 2. 의존성 설치
```bash
pip install openai python-dotenv requests beautifulsoup4 selenium
```

### 3. 경로 문제 해결
- 절대 경로 사용 시 실제 경로로 수정
- 상대 경로 사용 시 백엔드 프로젝트 구조에 맞게 조정
- `__file__` 변수를 활용한 동적 경로 설정 권장

### 4. 에러 처리
```python
try:
    has_schedule, tokens = detector.has_date(message)
    # 처리 로직
except Exception as e:
    print(f"오류 발생: {e}")
    # 에러 처리 로직
```

## 장점

✅ **코드 분리**: 백엔드와 완전히 분리된 독립적인 모듈  
✅ **직접 제어**: 클래스와 함수를 직접 호출하여 세밀한 제어 가능  
✅ **유연성**: 백엔드 프레임워크에 관계없이 사용 가능  
✅ **디버깅**: 각 단계별로 디버깅이 용이  
✅ **커스터마이징**: 필요에 따라 클래스 수정 가능  

## 문제 해결

### ImportError 발생 시
1. 경로가 올바른지 확인
2. `sys.path.append()` 호출 위치 확인
3. 파일 권한 확인

### OpenAI API 오류 시
1. API 키가 올바르게 설정되었는지 확인
2. `.env` 파일 위치 확인
3. 네트워크 연결 상태 확인

### 메모리 문제 시
1. 사용자별 대화 기록 관리
2. 주기적인 대화 기록 정리
3. 인스턴스 재사용 고려 