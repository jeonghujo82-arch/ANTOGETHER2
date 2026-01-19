import sys
import os

# 현재 파일의 디렉토리(프로젝트 루트)를 Python 경로에 추가
# 이렇게 하면 다른 폴더(예: ant_alarm, weather)의 모듈을 정상적으로 가져올 수 있습니다.
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from flask import Flask, request, jsonify, send_from_directory # Added send_from_directory
import mysql.connector
from mysql.connector import Error
import sys
import os
import json
from datetime import datetime, timedelta, timezone
from ant_alarm.mediator import ScheduleMediator
from image_extract.photo_analysis import PhotoAnalyzer
from image_extract.event_compare import EventPhotoComparator

from flask import Flask

app = Flask(
    __name__,
    static_folder="image_extract/images",       # ✅ 이미지 실제 폴더
    static_url_path="/static/images"            # ✅ 외부에서 접근할 경로
)


# CORS 헤더 수동 추가
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

def get_db():
    """데이터베이스 연결 함수"""
    try:
        # 1. Connect to MySQL server (without specifying a database)
        print("[get_db] 1. MySQL 서버에 연결 시도...")
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='root',
            charset='utf8mb4'
        )
        print("[get_db] 1. MySQL 서버 연결 성공.")
        
        # 2. Create the database if it doesn't exist
        cursor = connection.cursor()
        print("[get_db] 2. 'my_database' 데이터베이스 생성 시도...")
        cursor.execute("CREATE DATABASE IF NOT EXISTS my_database")
        print("[get_db] 2. 'CREATE DATABASE' 쿼리 실행 완료.")
        connection.commit()
        print("[get_db] 2. 커밋 완료.")
        cursor.close()
        
        # 3. Close the initial connection
        connection.close()
        print("[get_db] 3. 초기 연결 종료.")

        # 4. Reconnect to the specific 'my_database'
        print("[get_db] 4. 'my_database'로 재연결 시도...")
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='root',
            database='my_database',
            charset='utf8mb4'
        )
        print("[get_db] 4. 'my_database' 연결 성공.")
        return connection
    except Exception as e:
        print(f"[get_db] 데이터베이스 처리 중 심각한 오류: {e}")
        raise

def create_tables():
    """필요한 테이블들을 생성"""
    conn = None
    try:
        print("[create_tables] 테이블 생성을 시작합니다...")
        conn = get_db()
        cursor = conn.cursor()
        print("[create_tables] 데이터베이스 연결 및 커서 생성 완료.")
        
        # users 테이블 생성
        print("[create_tables] 'users' 테이블 생성 시도...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_num INT PRIMARY KEY AUTO_INCREMENT,
                user_id VARCHAR(50) NOT NULL UNIQUE,
                user_mail VARCHAR(100) NOT NULL,
                user_name VARCHAR(50) NOT NULL,
                user_phone VARCHAR(20),
                user_pass VARCHAR(128) NOT NULL
            )
        """)
        print("[create_tables] 'users' 테이블 생성 쿼리 완료.")
        
        # calendars 테이블 생성
        print("[create_tables] 'calendars' 테이블 생성 시도...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS calendars (
                calendar_id INT PRIMARY KEY AUTO_INCREMENT,
                calendar_name VARCHAR(100) NOT NULL,
                calendar_purpose VARCHAR(50),
                calendar_color VARCHAR(50),
                user_num INT NOT NULL,
                member_count INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_num) REFERENCES users(user_num) ON DELETE CASCADE
            )
        """)
        print("[create_tables] 'calendars' 테이블 생성 쿼리 완료.")
        
        # events 테이블 생성
        print("[create_tables] 'events' 테이블 생성 시도...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id INT PRIMARY KEY AUTO_INCREMENT,
                title VARCHAR(255) NOT NULL,
                content TEXT,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                start_time TIME NOT NULL,
                end_time TIME NOT NULL,
                color VARCHAR(50),
                calendar_id INT NOT NULL,
                user_num INT NOT NULL,
                image_path VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (calendar_id) REFERENCES calendars(calendar_id) ON DELETE CASCADE,
                FOREIGN KEY (user_num) REFERENCES users(user_num) ON DELETE CASCADE
            )
        """)
        print("[create_tables] 'events' 테이블 생성 쿼리 완료.")
        
        print("[create_tables] 모든 테이블 생성 쿼리 실행 후 커밋 시도...")
        conn.commit()
        cursor.close()
        print("[create_tables] 커밋 및 커서 닫기 완료. 테이블 생성 성공.")
        
    except Exception as e:
        print(f"[create_tables] 테이블 생성 중 오류 발생: {e}")
    finally:
        if conn and conn.is_connected():
            print("[create_tables] finally 블록에서 연결을 닫습니다.")
            conn.close()

# -----------------------------
# AI Chat Endpoint
# -----------------------------

# ant_chat_gpt 모듈 임포트를 위한 경로 추가 (최소 변경)
AI_MODULE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ai_chatbot', 'ant_chat_gpt')
if AI_MODULE_DIR not in sys.path:
    sys.path.insert(0, AI_MODULE_DIR)

try:
    # 공개 함수: run_datapcr(input_data: str, is_file: bool)
    from gpt_mediator import run_datapcr  # type: ignore
    _ai_available = True
except Exception as e:
    print(f"AI 모듈 로드 실패: {e}")
    _ai_available = False


@app.route('/api/ai/chat', methods=['POST'])
def ai_chat():
    if not _ai_available:
        return jsonify({
            'type': 'chat',
            'response': 'AI 모듈이 로드되지 않았습니다. 관리자에게 문의해주세요.',
            'candidates': [],
            'meta': { 'model': 'unavailable' }
        }), 500

    try:
        data = request.get_json(force=True, silent=False) or {}
        message = (data.get('message') or '').strip()
        context = data.get('context') or {}

        if not message:
            return jsonify({'message': 'message 필드는 필수입니다.'}), 400

        # AI 처리 호출
        ai_result = run_datapcr(message, is_file=False)

        # 응답 문자열 구성 (최소 구현: 결과 딕셔너리를 문자열로 직렬화)
        try:
            ai_text = json.dumps(ai_result, ensure_ascii=False)
        except Exception:
            ai_text = str(ai_result)

        response_body = {
            'type': 'chat',
            'response': ai_text,
            'candidates': [],
            'meta': { 'model': 'ant-chat-mediator' }
        }

        return jsonify(response_body), 200
    except Exception as e:
        print(f"/api/ai/chat 처리 중 오류: {e}")
        return jsonify({
            'type': 'chat',
            'response': '처리 중 오류가 발생했습니다.',
            'candidates': [],
            'meta': { 'model': 'ant-chat-mediator', 'error': str(e) }
        }), 500

@app.route('/test', methods=['GET'])
def test():
    return jsonify({'message': '서버가 정상 작동 중입니다'})

@app.route('/register', methods=['POST'])
def register():
    print("회원가입 엔드포인트 호출됨")
    data = request.get_json()
    print(f"회원가입 요청 데이터: {data}")
    
    # 프론트엔드에서 보내는 필드명으로 변경
    required_fields = ['email', 'password', 'username', 'phone']
    if not all(data.get(field) for field in required_fields):
        missing_fields = [field for field in required_fields if not data.get(field)]
        print(f"누락된 필드: {missing_fields}")
        return jsonify({'message': f'필수 필드가 누락되었습니다: {missing_fields}'}), 400
    
    try:
        conn = get_db()
        print("데이터베이스 연결 성공")
        
        cursor = conn.cursor()
        # 이미 존재하는 사용자인지 확인 (데이터베이스 스키마에 맞춤)
        sql = "SELECT * FROM users WHERE user_id=%s OR user_mail=%s"
        cursor.execute(sql, (data['email'], data['email']))
        existing_user = cursor.fetchone()
        print(f"기존 사용자 조회 결과: {existing_user}")
        
        if existing_user:
            cursor.close()
            conn.close()
            return jsonify({'message': '이미 존재하는 사용자입니다'}), 400
        
        # 새 사용자 등록 (데이터베이스 스키마에 맞춤)
        sql = """
            INSERT INTO users (user_id, user_mail, user_name, user_pass, user_phone) 
            VALUES (%s, %s, %s, %s, %s)
        """
        print(f"실행할 SQL: {sql}")
        print(f"삽입할 데이터: {(data['email'], data['email'], data['username'], data['password'], data['phone'])}")
        
        cursor.execute(sql, (data['email'], data['email'], data['username'], data['password'], data['phone']))
        conn.commit()
        user_num = cursor.lastrowid  # 생성된 사용자 번호 가져오기
        cursor.close()
        print(f"사용자 등록 완료 - user_num: {user_num}")
        
        return jsonify({
            'message': '가입 성공',
            'user_num': user_num
        }), 201
            
    except mysql.connector.Error as e:
        print(f"데이터베이스 오류: {e}")
        return jsonify({'message': f'데이터베이스 오류: {str(e)}'}), 500
    except Exception as e:
        print(f"서버 오류: {e}")
        return jsonify({'message': f'서버 오류: {str(e)}'}), 500
    finally:
        if 'conn' in locals():
            conn.close()

@app.route('/login', methods=['POST'])
def login():
    print("로그인 엔드포인트 호출됨")
    data = request.get_json()
    print(f"로그인 요청 데이터: {data}")
    
    if not data.get('email') or not data.get('password'):
        return jsonify({'message': '이메일과 비밀번호를 입력해주세요'}), 400
    
    try:
        conn = get_db()
        
        cursor = conn.cursor()
        # 데이터베이스 스키마에 맞춤
        sql = "SELECT user_num, user_id, user_mail, user_name FROM users WHERE (user_id=%s OR user_mail=%s) AND user_pass=%s"
        cursor.execute(sql, (data['email'], data['email'], data['password']))
        user_row = cursor.fetchone()
        print(f"로그인 사용자 조회 결과: {user_row}")
        
        if user_row:
            # mysql.connector는 튜플을 반환하므로 딕셔너리 형태로 변환
            user_dict = {
                'user_num': user_row[0], # 프론트엔드에서 기대하는 필드명
                'id': user_row[0],       # user_num (호환성을 위해 추가)
                'email': user_row[2],    # user_mail
                'username': user_row[3]  # user_name
            }
            cursor.close()
            conn.close()
            return jsonify({
                'message': '로그인 성공',
                'user': user_dict
            }), 200
        else:
            cursor.close()
            conn.close()
            return jsonify({'message': '이메일 또는 비밀번호가 잘못되었습니다'}), 401
                
    except mysql.connector.Error as e:
        print(f"데이터베이스 오류: {e}")
        return jsonify({'message': f'데이터베이스 오류: {str(e)}'}), 500
    except Exception as e:
        print(f"서버 오류: {e}")
        return jsonify({'message': f'서버 오류: {str(e)}'}), 500
    finally:
        if 'conn' in locals():
            conn.close()

@app.route('/logout', methods=['POST'])
def logout():
    return jsonify({"message": "로그아웃 성공"}), 200

@app.route('/api/events', methods=['POST'])
def create_event():
    data = request.get_json()
    print(f"이벤트 생성 요청 데이터: {data}")

    # 필수 필드 (content는 빈 문자열 허용)
    required_fields = ['title', 'start_date', 'end_date', 'start_time', 'end_time', 'color', 'calendar_id', 'user_num']
    missing_fields = [field for field in required_fields if data.get(field) is None or data.get(field) == '']

    if data.get('content') is None:
        missing_fields.append('content')

    if missing_fields:
        print(f"누락된 필드: {missing_fields}")
        return jsonify({'message': f'필수 필드가 누락되었습니다: {missing_fields}'}), 400

    try:
        calendar_id = int(data['calendar_id'])
        user_num = int(data['user_num'])
    except (ValueError, TypeError) as e:
        print(f"ID 변환 에러: {e}")
        return jsonify({'message': 'calendar_id와 user_num은 숫자여야 합니다'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            # --- 추가된 검증 로직 ---
            # 1. user_num이 실제로 users 테이블에 존재하는지 확인
            cursor.execute("SELECT 1 FROM users WHERE user_num = %s", (user_num,))
            if not cursor.fetchone():
                conn.close()
                return jsonify({'message': f'존재하지 않는 사용자입니다 (user_num: {user_num})'}), 404

            # 2. calendar_id가 실제로 calendars 테이블에 존재하는지 확인
            cursor.execute("SELECT 1 FROM calendars WHERE calendar_id = %s", (calendar_id,))
            if not cursor.fetchone():
                conn.close()
                return jsonify({'message': f'존재하지 않는 캘린더입니다 (calendar_id: {calendar_id})'}), 404
            # --- 검증 로직 끝 ---

            content = data.get('content', '')

            sql = """
                INSERT INTO events (title, content, start_date, end_date, start_time, end_time, color, calendar_id, user_num, created_at) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """
            cursor.execute(sql, (
                data['title'],
                content,
                data['start_date'],
                data['end_date'],
                data['start_time'],
                data['end_time'],
                data['color'],
                calendar_id,
                user_num
            ))
            conn.commit()  # 변경사항을 데이터베이스에 최종 저장
            event_id = cursor.lastrowid
            
        return jsonify({
            'message': '이벤트 생성 성공',
            'event_id': event_id
        }), 201
    except Exception as e:
        print(f"이벤트 생성 중 데이터베이스 또는 서버 오류: {e}")
        return jsonify({'message': '이벤트 생성 중 서버 오류가 발생했습니다.'}), 500
    finally:
        if conn and conn.is_connected():
            conn.close()

@app.route('/api/user/<user_num>/events', methods=['GET'])
def get_user_all_events(user_num):
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = """
                SELECT e.event_id, e.title, e.content, e.start_date, e.end_date, 
                       e.start_time, e.end_time, e.color, e.calendar_id, e.user_num, 
                       e.created_at, c.calendar_name, c.calendar_color, e.image_path
                FROM events e 
                JOIN calendars c ON e.calendar_id = c.calendar_id 
                WHERE e.user_num = %s 
                ORDER BY e.created_at DESC
            """
            cursor.execute(sql, (user_num,))
            events_data = cursor.fetchall()
            print(f"사용자 {user_num}의 이벤트 조회 결과: {events_data}")
            
            events = []
            for event in events_data:
                events.append({
                    'event_id': event[0],
                    'title': event[1],
                    'content': event[2],
                    'start_date': event[3].isoformat() if event[3] else None,
                    'end_date': event[4].isoformat() if event[4] else None,
                    'start_time': str(event[5]) if event[5] else None,
                    'end_time': str(event[6]) if event[6] else None,
                    'color': event[7],
                    'calendar_id': event[8],
                    'user_num': event[9],
                    'created_at': event[10].isoformat() if event[10] else None,
                    'calendar_name': event[11],
                    'calendar_color': event[12],
                    'image_path': event[13]
                })
            
        return jsonify({
            'message': '사용자 전체 이벤트 조회 성공',
            'events': events
        }), 200
    except Exception as e:
        print(f"사용자 전체 이벤트 조회 에러: {e}")
        return jsonify({'message': '서버 오류'}), 500
    finally:
        conn.close()


@app.route('/api/calendars', methods=['POST'])
def create_calendar():
    data = request.get_json()
    print(f"캘린더 생성 요청 데이터: {data}")
    
    required_fields = ['calendar_name', 'calendar_purpose', 'calendar_color', 'user_num']
    missing_fields = [field for field in required_fields if not data.get(field)]
    
    if missing_fields:
        print(f"누락된 필드: {missing_fields}")
        return jsonify({'message': f'필수 필드가 누락되었습니다: {missing_fields}'}), 400
    
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO calendars (calendar_name, calendar_purpose, calendar_color, user_num, created_at) 
                VALUES (%s, %s, %s, %s, NOW())
            """
            cursor.execute(sql, (
                data['calendar_name'],
                data['calendar_purpose'],
                data['calendar_color'],
                data['user_num']
            ))
            conn.commit()
            calendar_id = cursor.lastrowid
            
        return jsonify({
            'message': '캘린더 생성 성공',
            'calendar_id': calendar_id
        }), 201
    except Exception as e:
        print(f"캘린더 생성 에러: {e}")
        return jsonify({'message': '서버 오류'}), 500
    finally:
        conn.close()

@app.route('/api/calendars/<user_num>', methods=['GET'])
def get_user_calendars(user_num):
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = "SELECT calendar_id, calendar_name, calendar_purpose, calendar_color, created_at FROM calendars WHERE user_num = %s ORDER BY created_at DESC"
            cursor.execute(sql, (user_num,))
            calendars_data = cursor.fetchall()
            print(f"사용자 {user_num}의 캘린더 조회 결과: {calendars_data}")
            
            # 캘린더 데이터를 딕셔너리 형태로 변환
            calendars = []
            for calendar in calendars_data:
                calendars.append({
                    'calendar_id': calendar[0],
                    'calendar_name': calendar[1],
                    'calendar_purpose': calendar[2],
                    'calendar_color': calendar[3],
                    'created_at': calendar[4].isoformat() if calendar[4] else None
                })
            
        return jsonify({
            'message': '캘린더 조회 성공',
            'calendars': calendars
        }), 200
    except Exception as e:
        print(f"캘린더 조회 에러: {e}")
        return jsonify({'message': '서버 오류'}), 500
    finally:
        conn.close()

@app.route('/api/events/<event_id>', methods=['DELETE'])
def delete_event(event_id):
    print(f"이벤트 삭제 요청: event_id={event_id}")
    
    try:
        event_id = int(event_id)
    except (ValueError, TypeError) as e:
        print(f"event_id 변환 에러: {e}")
        return jsonify({'message': 'event_id는 숫자여야 합니다'}), 400
    
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            # 먼저 이벤트가 존재하는지 확인
            sql = "SELECT * FROM events WHERE event_id = %s"
            cursor.execute(sql, (event_id,))
            event = cursor.fetchone()
            
            if not event:
                return jsonify({'message': '존재하지 않는 이벤트입니다'}), 404
            
            # 이벤트 삭제
            sql = "DELETE FROM events WHERE event_id = %s"
            cursor.execute(sql, (event_id,))
            conn.commit()
            
            print(f"이벤트 삭제 완료: event_id={event_id}")
            
        return jsonify({
            'message': '이벤트 삭제 성공',
            'event_id': event_id
        }), 200
    except Exception as e:
        print(f"이벤트 삭제 에러: {e}")
        return jsonify({'message': '서버 오류'}), 500
    finally:
        conn.close()

def verify_setup():
    """데이터베이스와 테이블이 실제로 생성되었는지 확인"""
    conn = None
    try:
        print("\n" + "="*30)
        print("  DATABASE SETUP VERIFICATION")
        print("="*30)
        conn = get_db()
        cursor = conn.cursor()

        # 1. List all databases
        cursor.execute("SHOW DATABASES;")
        databases = [db[0] for db in cursor.fetchall()]
        print(f"\n[VERIFY] 현재 MySQL 서버의 모든 데이터베이스:\n{databases}")
        if 'my_database' in databases:
            print("-> 'my_database'가 성공적으로 생성되었습니다.")
        else:
            print("-> [!] 'my_database'를 찾을 수 없습니다.")

        # 2. List all tables in my_database
        cursor.execute("USE my_database;")
        cursor.execute("SHOW TABLES;")
        tables = [table[0] for table in cursor.fetchall()]
        print(f"\n[VERIFY] 'my_database' 안의 모든 테이블:\n{tables}")
        
        expected_tables = {'users', 'calendars', 'events'}
        if expected_tables.issubset(set(tables)):
            print("-> 'users', 'calendars', 'events' 테이블이 모두 성공적으로 생성되었습니다.")
        else:
            print(f"-> [!] 일부 테이블이 누락되었습니다. (기대: {expected_tables}, 실제: {set(tables)})")

        print("\n" + "="*30)
        print("  VERIFICATION COMPLETE")
        print("="*30 + "\n")

    except Exception as e:
        print(f"\n[VERIFY] 검증 중 오류 발생: {e}\n")
    finally:
        if conn and conn.is_connected():
            conn.close()

from datetime import datetime, timedelta, timezone

@app.route('/api/ai/alarms/diss', methods=['POST'])
def ai_alarm_diss():
    """AI 알람 호출 기능 (3일 이내 일정에 대한 날씨 조언)"""
    try:
        data = request.get_json()
        print(f"[/api/ai/alarms/diss] 요청 수신: {data}")

        event_num = data.get('event_num')
        event_st_str = data.get('event_st_data') # '2025-08-22T10:00:00+09:00' 형태의 문자열

        # 1. 날짜 문자열을 파이썬 datetime 객체로 변환
        #    (ISO 8601 형식을 파싱)
        event_start_date = datetime.fromisoformat(event_st_str)

        # 2. "오늘" 날짜와 비교하기 위해 현재 시간 구하기 (UTC 기준)
        now_utc = datetime.now(timezone.utc)

        # 3. 일정 시작 날짜와 현재 날짜의 차이 계산
        time_difference = event_start_date - now_utc

        # 4. "3일 이내" 조건 확인 및 AI 코멘트 생성
        if timedelta(days=0) <= time_difference <= timedelta(days=3):
            # 3일 이내의 일정인 경우
            reason = "3일 이내의 근접 일정"
            # (실제 구현 시 여기에 날씨 API 호출 로직이 들어감)
            weather_comment = "주말에 비 소식이 있습니다. 외출 시 우산을 챙기세요!"
            alarm_comment = f"AI 날씨 조언: {weather_comment}"
        else:
            # 3일 이내의 일정이 아닌 경우
            reason = "분석 해당 없음"
            alarm_comment = "AI 코멘트: 해당 일정에 대한 특별한 알림이 없습니다."

        # 5. 프론트엔드로 보낼 응답 데이터 구성
        response_data = {
            "schedule_id": event_num,
            "reason": reason,
            "alarm": alarm_comment
        }

        return jsonify(response_data), 200

    except Exception as e:
        print(f"[/api/ai/alarms/diss] 오류 발생: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/notifications', methods=['GET'])
def get_notifications():
    """
    ScheduleMediator를 사용하여,
    3일 내 일정이 있으면 날씨 조언을, 없으면 지난달 코멘트를 반환합니다.
    """
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        user_num = 1 
        calendar_id = request.args.get('calendar_id') # 캘린더 ID를 쿼리 파라미터에서 가져옴

        # 2. AI 분석에 필요한 형식으로 사용자의 모든 이벤트 데이터를 가져옵니다.
        # ScheduleMediator가 {'start_date': '...', 'title': '...'} 형태를 기대합니다.
        sql = "SELECT title, DATE_FORMAT(start_date, %s) as start_date, DATE_FORMAT(end_date, %s) as end_date FROM events WHERE user_num = %s"
        params = ('%Y-%m-%d', '%Y-%m-%d', user_num)
        
        if calendar_id: # 캘린더 ID가 있으면 필터링 조건 추가
            sql += " AND calendar_id = %s"
            params = ('%Y-%m-%d', '%Y-%m-%d', user_num, calendar_id)

        cursor.execute(sql, params)
        schedules = cursor.fetchall()

        print(f"[DEBUG] Fetched schedules for AI analysis: {schedules}")

        # 3. ScheduleMediator를 생성하고 실행합니다.
        mediator = ScheduleMediator()
        ai_comment = mediator.run(schedules)

        # 4. AI 코멘트의 내용에 따라 title과 badge를 결정합니다.
        if "날씨" in ai_comment or "우산" in ai_comment or "외출" in ai_comment:
            title = "주간 날씨 브리핑"
            badge = "날씨"
        else:
            title = "월간 리포트"
            badge = "리포트"

        response_data = {
            "id": f"notif_{user_num}_{datetime.now().timestamp()}",
            "title": title,
            "message": ai_comment,
            "badge": badge
        }
        return jsonify(response_data)

    except Exception as e:
        print(f"[/api/notifications] 처리 중 오류: {e}")
        return jsonify({"error": "알림 생성 중 오류 발생"}), 500
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/api/notifications/respond', methods=['POST'])
def respond_notification():
    """(DUMMY) 알림 응답을 처리하는 가짜 API"""
    data = request.get_json()
    print(f"[/api/notifications/respond] 알림 응답 수신: {data}")
    # 실제로는 이 응답을 데이터베이스에 기록해야 합니다.
    return jsonify({"message": "응답이 성공적으로 기록되었습니다."})


@app.route('/api/ai/alarms/photo', methods=['POST'])
def ai_alarm_image_analysis():
    """AI 알람 호출 기능 3: 이미지 경로를 받아 분석 및 일정과 비교"""
    conn = None
    try:
        data = request.get_json()
        image_path = data.get('image_path') # 요청 데이터에서 이미지 경로를 가져옴
        user_num = 1 # 임시 사용자 번호 (실제 로그인 사용자 ID로 대체 필요)
        
        print(f"[/api/ai/alarms/photo] 이미지 분석 요청 수신: {image_path}")

        if not image_path:
            return jsonify({"error": "image_path 필드는 필수입니다."}), 400

        # 1. PhotoAnalyzer 초기화 및 이미지 메타데이터/내용 분석
        analyzer = PhotoAnalyzer()
        
        # 1-1. 사진 촬영일자 추출
        taken_date_dt = analyzer.get_taken_date(image_path)
        if not taken_date_dt:
            return jsonify({"message": "사진에서 촬영일자를 추출할 수 없습니다.", "reason": "날짜 추출 실패"}), 400
        
        taken_date_str = taken_date_dt.strftime("%Y-%m-%d")
        print(f"[ImageAnalysis] 사진 촬영일자: {taken_date_str}")

        # 1-2. 이미지 내용 요약 (GPT 호출)
        image_summary_json_str, token_info = analyzer.extract_summary(image_path)
        if not image_summary_json_str:
            return jsonify({"message": "사진 내용 요약에 실패했습니다.", "reason": "GPT 요약 실패"}), 500
        
        # GPT 응답이 JSON 문자열이므로 파싱
        try:
            image_summary = json.loads(image_summary_json_str)
        except json.JSONDecodeError:
            print(f"[ImageAnalysis] GPT 요약 결과 JSON 파싱 실패: {image_summary_json_str}")
            return jsonify({"message": "사진 요약 결과 형식이 올바르지 않습니다.", "reason": "GPT 응답 파싱 실패"}), 500

        # 2. EventPhotoComparator 초기화
        comparator = EventPhotoComparator()

        # 3. 데이터베이스에서 해당 날짜의 일정 조회
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        
        sql = "SELECT event_id, title, content FROM events WHERE user_num = %s AND start_date = %s"
        cursor.execute(sql, (user_num, taken_date_str))
        events_on_date = cursor.fetchall()
        
        if not events_on_date:
            return jsonify({"message": f"{taken_date_str}에 일정이 없습니다. 사진을 기록할 수 없습니다.", "reason": "일정 없음"}), 200

        # 4. 각 일정과 사진 내용 비교
        matched_event_id = None
        match_explanation = ""
        for event in events_on_date:
            event_text = f"제목: {event['title']}. 내용: {event['content']}"
            is_match, explanation, token_usage = comparator.compare(event_text, image_summary)
            
            print(f"[ImageAnalysis] 일정 ID {event['event_id']} 비교 결과: {is_match}, 설명: {explanation}")

            if is_match:
                matched_event_id = event['event_id']
                match_explanation = explanation
                break # 첫 번째 일치하는 일정에 기록
        
        # 5. 일치하는 일정이 있으면 사진 경로 기록 (DB 업데이트)
        if matched_event_id:
            # --- 중요: events 테이블에 image_path 컬럼이 있어야 합니다! ---
            # 예: ALTER TABLE events ADD COLUMN image_path VARCHAR(255);
            # Extract filename from the full path
            image_filename = os.path.basename(image_path)
            update_sql = "UPDATE events SET image_path = %s WHERE event_id = %s"
            cursor.execute(update_sql, (image_filename, matched_event_id)) # Store filename only
            conn.commit()
            print(f"[ImageAnalysis] 일정 ID {matched_event_id}에 사진 경로 기록 완료: {image_filename}")
            
            response_data = [{
                "schedule_id": matched_event_id,
                "reason": "사진 감지 및 일정 일치",
                "alarm": f"AI 코멘트: 사진이 일정에 기록되었습니다. {match_explanation}"
            }]
            return jsonify(response_data), 200
        else:
            return jsonify({"message": f"{taken_date_str}의 일정과 사진 내용이 일치하지 않습니다.", "reason": "일정 불일치"}), 200

    except FileNotFoundError as e:
        print(f"[ImageAnalysis] 파일 없음 오류: {e}")
        return jsonify({"error": str(e), "message": "지정된 이미지 파일을 찾을 수 없습니다.", "reason": "파일 없음"}), 404
    except ValueError as e:
        print(f"[ImageAnalysis] 값 오류: {e}")
        return jsonify({"error": str(e), "message": "이미지 분석 중 오류가 발생했습니다.", "reason": "분석 오류"}), 500
    except Exception as e:
        print(f"[/api/ai/alarms/photo] 알 수 없는 오류: {e}")
        return jsonify({"error": str(e), "message": "이미지 분석 중 알 수 없는 오류가 발생했습니다.", "reason": "서버 오류"}), 500
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


@app.route('/images/<filename>')
def serve_image(filename):
    image_dir = os.path.join(PROJECT_ROOT, 'image_extract', 'images')
    return send_from_directory(image_dir, filename)

if __name__ == '__main__':
    print("Flask 서버를 시작합니다...")
    print("데이터베이스 및 테이블을 확인 중...")
    create_tables()
    verify_setup() # 검증 함수 호출 추가
    app.run(debug=True, host='127.0.0.1', port=5000)