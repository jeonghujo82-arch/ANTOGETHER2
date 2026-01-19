"""
Flask 백엔드에서 Ant Chat GPT 클래스를 직접 호출하는 예시
이 파일은 Flask 프로젝트에서 사용할 수 있습니다.
"""

import sys
import os
from flask import Flask, request, jsonify
from flask_cors import CORS

# ant_chat_gpt 폴더 경로 추가
ant_chat_path = os.path.join(os.path.dirname(__file__), '..', 'ant_chat_gpt')
sys.path.append(ant_chat_path)

# 클래스 import
from detector import GPTDateDetector, generate_simple_reply
from gpt_mediator import run_datapcr

app = Flask(__name__)
CORS(app)  # CORS 설정 (필요시)

class FlaskChatService:
    """
    Flask에서 사용할 채팅 서비스 클래스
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
    
    def process_file(self, file_path: str, user_id: str):
        """파일 처리"""
        try:
            schedule_data = run_datapcr(file_path, is_file=True)
            return {
                "success": True,
                "type": "file_processing",
                "schedule_data": schedule_data,
                "file_path": file_path,
                "user_id": user_id
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "file_path": file_path,
                "user_id": user_id
            }
    
    def reset_user_conversation(self, user_id: str):
        """특정 사용자의 대화 기록 초기화"""
        if user_id in self.user_conversations:
            self.user_conversations[user_id] = []
        return {"success": True, "message": f"사용자 {user_id}의 대화 기록이 초기화되었습니다."}

# Flask 서비스 인스턴스 생성
chat_service = FlaskChatService()

# Flask 라우트 정의
@app.route('/api/chat/process', methods=['POST'])
def process_chat_message():
    """
    채팅 메시지 처리 API 엔드포인트
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "error": "요청 데이터가 없습니다."
            }), 400
        
        message = data.get('message', '')
        user_id = data.get('user_id', 'anonymous')
        
        if not message:
            return jsonify({
                "success": False,
                "error": "메시지가 비어있습니다."
            }), 400
        
        # 메시지 처리
        result = chat_service.process_message(message, user_id)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/chat/reset', methods=['POST'])
def reset_conversation():
    """
    대화 기록 초기화 API 엔드포인트
    """
    try:
        data = request.get_json()
        user_id = data.get('user_id', 'anonymous') if data else 'anonymous'
        
        result = chat_service.reset_user_conversation(user_id)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/chat/file', methods=['POST'])
def process_file():
    """
    파일 처리 API 엔드포인트
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "error": "요청 데이터가 없습니다."
            }), 400
        
        file_path = data.get('file_path', '')
        user_id = data.get('user_id', 'anonymous')
        
        if not file_path:
            return jsonify({
                "success": False,
                "error": "파일 경로가 비어있습니다."
            }), 400
        
        # 파일 처리
        result = chat_service.process_file(file_path, user_id)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """헬스 체크 엔드포인트"""
    return jsonify({
        "success": True,
        "message": "Ant Chat GPT 서비스가 정상 작동 중입니다."
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 