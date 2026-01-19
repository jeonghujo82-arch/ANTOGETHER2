"""
Django 백엔드에서 Ant Chat GPT 클래스를 직접 호출하는 예시
이 파일은 Django 프로젝트의 views.py나 services.py에서 사용할 수 있습니다.
"""

import sys
import os
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json

# ant_chat_gpt 폴더 경로 추가
# 프로젝트 구조에 따라 경로를 조정하세요
ant_chat_path = os.path.join(os.path.dirname(__file__), '..', 'ant_chat_gpt')
sys.path.append(ant_chat_path)

# 클래스 import
from detector import GPTDateDetector, generate_simple_reply
from gpt_mediator import run_datapcr

class DjangoChatService:
    """
    Django에서 사용할 채팅 서비스 클래스
    """
    
    def __init__(self):
        self.detector = GPTDateDetector()
        # 사용자별 대화 기록을 저장할 딕셔너리
        self.user_conversations = {}
    
    def process_message(self, message: str, user_id: str):
        """
        사용자 메시지 처리
        
        Args:
            message: 사용자 입력 메시지
            user_id: 사용자 ID
            
        Returns:
            dict: 처리 결과
        """
        try:
            # 사용자별 대화 기록 초기화 (없으면)
            if user_id not in self.user_conversations:
                self.user_conversations[user_id] = []
            
            # 1. 일정 포함 여부 확인
            has_schedule, tokens = self.detector.has_date(message)
            
            result = {
                "success": True,
                "has_schedule": has_schedule,
                "tokens_used": tokens,
                "user_id": user_id,
                "message": message
            }
            
            if has_schedule:
                # 2. 일정이 있으면 일정 처리
                schedule_data = run_datapcr(message, is_file=False)
                result["type"] = "schedule"
                result["schedule_data"] = schedule_data
                result["reply"] = None
                
            else:
                # 3. 일정이 없으면 일반 대화
                reply = generate_simple_reply(message, self.user_conversations[user_id])
                result["type"] = "conversation"
                result["reply"] = reply
                result["schedule_data"] = None
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": message,
                "user_id": user_id
            }
    
    def reset_user_conversation(self, user_id: str):
        """특정 사용자의 대화 기록 초기화"""
        if user_id in self.user_conversations:
            self.user_conversations[user_id] = []
        return {"success": True, "message": f"사용자 {user_id}의 대화 기록이 초기화되었습니다."}

# Django View 예시
chat_service = DjangoChatService()

@csrf_exempt
@require_http_methods(["POST"])
def process_chat_message(request):
    """
    채팅 메시지 처리 API 엔드포인트
    """
    try:
        data = json.loads(request.body)
        message = data.get('message', '')
        user_id = data.get('user_id', 'anonymous')
        
        if not message:
            return JsonResponse({
                "success": False,
                "error": "메시지가 비어있습니다."
            }, status=400)
        
        # 메시지 처리
        result = chat_service.process_message(message, user_id)
        
        return JsonResponse(result)
        
    except json.JSONDecodeError:
        return JsonResponse({
            "success": False,
            "error": "잘못된 JSON 형식입니다."
        }, status=400)
    except Exception as e:
        return JsonResponse({
            "success": False,
            "error": str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def reset_conversation(request):
    """
    대화 기록 초기화 API 엔드포인트
    """
    try:
        data = json.loads(request.body)
        user_id = data.get('user_id', 'anonymous')
        
        result = chat_service.reset_user_conversation(user_id)
        return JsonResponse(result)
        
    except Exception as e:
        return JsonResponse({
            "success": False,
            "error": str(e)
        }, status=500)

# Django URL 설정 예시 (urls.py)
"""
from django.urls import path
from . import django_integration_example

urlpatterns = [
    path('api/chat/process/', django_integration_example.process_chat_message, name='process_chat'),
    path('api/chat/reset/', django_integration_example.reset_conversation, name='reset_conversation'),
]
""" 