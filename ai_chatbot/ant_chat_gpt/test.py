import os
import sys
import json

# 프로젝트 루트를 Python 경로에 추가
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def run_all_tests():
    """모든 테스트를 한 번에 실행"""
    print("=== GPT Mediator 전체 테스트 실행 ===\n")
    
    # 사용자로부터 한 번만 입력 받기
    print("테스트할 텍스트 또는 파일 경로를 입력하세요:")
    print("텍스트 예시: '내일 오후 3시에 회의가 있습니다'")
    print("파일 예시: test.txt")
    
    try:
        input_data = input("\n입력: ").strip()
        
        if not input_data:
            print("입력이 없습니다.")
            return
        
        print(f"\n입력된 내용: {input_data}")
        print("=" * 50)
        
        # 1. 기본 기능 테스트
        print("1️⃣ 기본 기능 테스트")
        print("-" * 30)
        run_basic_tests()
        print()
        
        # 2. 입력 타입에 따른 테스트
        if os.path.exists(input_data):
            print("2️⃣ 파일 처리 테스트 (파일로 감지됨)")
            print("-" * 30)
            test_file_processing(input_data)
        else:
            print("2️⃣ 텍스트 처리 테스트 (텍스트로 감지됨)")
            print("-" * 30)
            test_text_processing(input_data)
        print()
        
        # 3. GPT Mediator 통합 테스트
        print("3️⃣ GPT Mediator 통합 테스트")
        print("-" * 30)
        test_gpt_mediator(input_data)
        print()
        
        print("모든 테스트 완료!")

    except Exception as e:
        print(f"❌ 테스트 실행 중 오류 발생: {e}")


def test_text_processing(test_text):
    """텍스트 처리 테스트"""
    print("테스트할 텍스트를 입력하세요 (예: '내일 오후 3시에 회의가 있습니다')")

    try:
        test_text = input("텍스트: ").strip()

        if not test_text:
            print("❌ 텍스트가 입력되지 않았습니다.")
            return

        print(f"\n📥 입력 메시지: {test_text}")

        from detector import GPTDateDetector
        detector = GPTDateDetector()

        # 1️⃣ 일정 생성 의도 판단
        has_intent, usage_intent = detector.has_date(test_text)
        print(f"✅ 일정 생성 의도 판단 결과: {has_intent}")

        if not has_intent:
            # ❌ 일정 생성 의도 없음 → 대화로 처리
            reply = detector.generate_simple_reply(test_text)
            print(f"📤 결과: {reply}")
            return

        # 2️⃣ 날짜 정보 유무 판단
        has_date_info, usage_info = detector.has_date_info(test_text)
        print(f"✅ 날짜 정보 유무 판단 결과: {has_date_info}")

        if has_date_info:
            # ✅ GPT로 일정 추출
            schedule_data, usage = detector.extract_schedule(test_text)
            print("📅 GPT 일정 추출 결과:")
            print(json.dumps(schedule_data, indent=2, ensure_ascii=False))
        else:
            # 🔄 날짜 정보 없음 → 크롤링
            print("📡 날짜 정보 없음 → 뉴스 크롤링으로 전환")
            try:
                extractor = detector.crawlr
                result = extractor.extraction(test_text)
                if isinstance(result, str):
                    result = json.loads(result)
                print("📅 크롤링 일정 추출 결과:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
            except Exception as e:
                print("❌ 크롤링 중 오류 발생:", e)

    except Exception as e:
        print(f"❌ 텍스트 처리 중 오류 발생: {e}")



def test_file_processing(file_path):
    """파일 처리 테스트"""
    try:
        print(f"파일 경로: {file_path}")
        
        # 파일 정보 확인
        file_size = os.path.getsize(file_path)
        file_ext = os.path.splitext(file_path)[1].lower()
        print(f"파일 크기: {file_size} bytes")
        print(f"파일 확장자: {file_ext}")
        
        # 지원되는 확장자인지 확인
        supported_extensions = ['.txt', '.docx', '.xlsx', '.xls', '.jpg', '.jpeg', '.png', '.pdf']
        if file_ext in supported_extensions:
            print("✅ 지원되는 파일 형식입니다.")
            
            # 파일 처리 테스트
            try:
                from gpt_extractor.datapcr_gpt import CalendarDataProcessor
                processor = CalendarDataProcessor()

                print("파일 처리 중...")
                result = processor.process(file_path)
                print(f"✅ 파일 처리 성공!")
                print(f"결과: {result}")

            except ImportError as e:
                print(f"❌ datapcr_gpt 모듈 import 실패: {e}")
            except Exception as e:
                print(f"❌ 파일 처리 실패: {e}")
        else:
            print(f"❌ 지원되지 않는 파일 형식입니다: {file_ext}")
            print(f"지원되는 형식: {', '.join(supported_extensions)}")
            
    except Exception as e:
        print(f"❌ 파일 테스트 실패: {e}")


def test_gpt_mediator(input_data):
    """GPT Mediator 통합 테스트"""
    try:
        # 파일 경로인지 확인
        if os.path.exists(input_data):
            print("파일로 감지되어 파일 처리 모드로 실행합니다.")
            try:
                from gpt_mediator import run_datapcr
                result = run_datapcr(input_data, is_file=True)
                print(f"✅ 파일 처리 결과: {result}")
            except ImportError as e:
                print(f"❌ gpt_mediator 모듈 import 실패: {e}")
            except Exception as e:
                print(f"❌ 파일 처리 오류: {e}")
        else:
            print("텍스트로 감지되어 텍스트 처리 모드로 실행합니다.")
            try:
                from gpt_mediator import run_datapcr
                result = run_datapcr(input_data, is_file=False)
                print(f"✅ 텍스트 처리 결과: {result}")
            except ImportError as e:
                print(f"❌ gpt_mediator 모듈 import 실패: {e}")
            except Exception as e:
                print(f"❌ 텍스트 처리 오류: {e}")
                
    except Exception as e:
        print(f"❌ 통합 테스트 실패: {e}")

def run_basic_tests():
    """기본 기능 테스트"""
    try:
        # 모듈 import 테스트
        print("모듈 import 테스트 중...")

        try:
            from detector import GPTDateDetector
            print("✅ detector 모듈 import 성공")
        except ImportError as e:
            print(f"❌ detector 모듈 import 실패: {e}")

        try:
            from gpt_extractor.datapcr_gpt import CalendarDataProcessor
            print("✅ datapcr_gpt 모듈 import 성공")
        except ImportError as e:
            print(f"❌ datapcr_gpt 모듈 import 실패: {e}")

        try:
            from gpt_mediator import run_datapcr
            print("✅ gpt_mediator 모듈 import 성공")
        except ImportError as e:
            print(f"❌ gpt_mediator 모듈 import 실패: {e}")

        # 파일 I/O 테스트
        print("\n파일 I/O 테스트 중...")
        test_file = "test_basic.txt"
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("테스트 내용")

        if os.path.exists(test_file):
            print("✅ 파일 생성 및 존재 확인 성공")
            os.remove(test_file)
            print("✅ 파일 삭제 성공")
        else:
            print("❌ 파일 생성 실패")

    except Exception as e:
        print(f"❌ 기본 테스트 실패: {e}")

if __name__ == "__main__":
    run_all_tests()
