from flask import Flask, request, jsonify
import pymysql

app = Flask(__name__)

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
        connection = pymysql.connect(
            host='localhost',
            user='root',
            password='root',
            database='my_database',
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        print("데이터베이스 연결 성공")
        return connection
    except Exception as e:
        print(f"데이터베이스 연결 실패: {e}")
        raise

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
        
        with conn.cursor() as cursor:
            # 이미 존재하는 사용자인지 확인 (데이터베이스 스키마에 맞춤)
            sql = "SELECT * FROM users WHERE user_id=%s OR user_mail=%s"
            cursor.execute(sql, (data['email'], data['email']))
            existing_user = cursor.fetchone()
            print(f"기존 사용자 조회 결과: {existing_user}")
            
            if existing_user:
                return jsonify({'message': '이미 존재하는 사용자입니다'}), 400
            
            # 새 사용자 등록 (데이터베이스 스키마에 맞춤)
            sql = """
                INSERT INTO users (user_id, user_mail, user_name, user_pass, user_phone) 
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(sql, (data['email'], data['email'], data['username'], data['password'], data['phone']))
            conn.commit()
            print("사용자 등록 완료")
            
            return jsonify({'message': '회원가입 성공'}), 200
            
    except pymysql.Error as e:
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
        
        with conn.cursor() as cursor:
            # 데이터베이스 스키마에 맞춤
            sql = "SELECT * FROM users WHERE (user_id=%s OR user_mail=%s) AND user_pass=%s"
            cursor.execute(sql, (data['email'], data['email'], data['password']))
            user = cursor.fetchone()
            print(f"로그인 사용자 조회 결과: {user}")
            
            if user:
                return jsonify({
                    'message': '로그인 성공',
                    'user': {
                        'id': user['user_num'],
                        'email': user['user_mail'],
                        'username': user['user_name']
                    }
                }), 200
            else:
                return jsonify({'message': '이메일 또는 비밀번호가 잘못되었습니다'}), 401
                
    except pymysql.Error as e:
        print(f"데이터베이스 오류: {e}")
        return jsonify({'message': f'데이터베이스 오류: {str(e)}'}), 500
    except Exception as e:
        print(f"서버 오류: {e}")
        return jsonify({'message': f'서버 오류: {str(e)}'}), 500
    finally:
        if 'conn' in locals():
            conn.close()

# 캘린더 관련 API들은 나중에 추가

if __name__ == '__main__':
    print("Flask 서버를 시작합니다...")
    app.run(debug=True, host='0.0.0.0', port=5000)
