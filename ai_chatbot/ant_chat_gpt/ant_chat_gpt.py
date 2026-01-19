"""
Ant Chat GPT - 백엔드 연동용 메인 인터페이스
백엔드에서 이 클래스를 import하여 사용할 수 있습니다.
"""

from detector import GPTDateDetector, generate_simple_reply
from gpt_mediator import run_datapcr
import os
from typing import Dict, Any, Tuple, Optional

class AntChatGPT:
    """
    백엔드에서 사용할 수 있는 통합 인터페이스 클래스
    """
    
    def __init__(self, model: str = "gpt-4o-mini"):
        """
        AntChatGPT 초기화
        
        Args:
            model: 사용할 GPT 모델명 (기본값: gpt-4o-mini)
        """
        self.detector = GPTDateDetector(model=model)
        self.conversation_history = []
        
    def process_message(self, message: str) -> Dict[str, Any]:
        """
        사용자 메시지를 처리하여 결과를 반환
        
        Args:
            message: 사용자 입력 메시지
            
        Returns:
            {
                "has_schedule": bool,           # 일정 포함 여부
                "tokens_used": dict,            # 토큰 사용량
                "reply": str,                   # GPT 응답 (일정이 없을 때)
                "schedule_data": dict,          # 일정 데이터 (일정이 있을 때)
                "type": str                     # 처리 타입 ("schedule" 또는 "conversation")
            }
        """
        # 1. 일정 포함 여부 확인
        has_schedule, tokens = self.detector.has_date(message)
        
        result = {
            "has_schedule": has_schedule,
            "tokens_used": tokens,
            "type": "schedule" if has_schedule else "conversation"
        }
        
        if has_schedule:
            # 2. 일정이 있으면 일정 처리
            try:
                schedule_data = run_datapcr(message, is_file=False)
                result["schedule_data"] = schedule_data
                result["reply"] = None
            except Exception as e:
                result["error"] = str(e)
                result["reply"] = "일정 처리 중 오류가 발생했습니다."
        else:
            # 3. 일정이 없으면 일반 대화
            try:
                reply = generate_simple_reply(message, self.conversation_history)
                result["reply"] = reply
                result["schedule_data"] = None
            except Exception as e:
                result["error"] = str(e)
                result["reply"] = "대화 처리 중 오류가 발생했습니다."
        
        return result
    
    def process_file(self, file_path: str) -> Dict[str, Any]:
        """
        파일을 처리하여 일정 정보를 추출
        
        Args:
            file_path: 처리할 파일 경로
            
        Returns:
            {
                "schedule_data": dict,          # 추출된 일정 데이터
                "tokens_used": dict,            # 토큰 사용량
                "type": str                     # 처리 타입
            }
        """
        try:
            schedule_data = run_datapcr(file_path, is_file=True)
            return {
                "schedule_data": schedule_data,
                "type": "file_processing",
                "file_path": file_path
            }
        except Exception as e:
            return {
                "error": str(e),
                "type": "file_processing",
                "file_path": file_path
            }
    
    def reset_conversation(self):
        """대화 기록을 초기화합니다."""
        self.conversation_history = []
    
    def get_conversation_history(self) -> list:
        """현재 대화 기록을 반환합니다."""
        return self.conversation_history.copy()

# 사용 예시
if __name__ == "__main__":
    # 초기화
    ant_chat = AntChatGPT()
    
    # 메시지 처리 테스트
    test_messages = [
        "안녕하세요",
        "내일 오후 3시에 회의가 있어요",
        "오늘 날씨가 좋네요"
    ]
    
    for message in test_messages:
        print(f"\n입력: {message}")
        result = ant_chat.process_message(message)
        print(f"결과: {result}") 