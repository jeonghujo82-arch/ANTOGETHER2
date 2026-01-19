import requests
import pandas as pd
from datetime import datetime, timedelta
import openai
import os
from dotenv import load_dotenv
import json

load_dotenv()

class WeatherCommentator:
    def __init__(self, model="gpt-4o-mini"):
        self.model = model
        self.kma_key = os.getenv("KMA_API_KEY")
        self.openai_key = os.getenv("OPENAI_API_KEY")
        if not self.kma_key:
            raise ValueError("KMA_API_KEY가 .env에 설정되지 않았습니다.")
        if not self.openai_key:
            raise ValueError("OPENAI_API_KEY가 .env에 설정되지 않았습니다.")
        self.client = openai.OpenAI(api_key=self.openai_key)

    def fetch_tomorrow_weather(self):
        """기상청 API로 내일 날씨 예보 데이터를 가져옵니다."""
        now = datetime.now()
        tomorrow = now + timedelta(days=1)
        fcst_date = tomorrow.strftime("%Y%m%d")  # 필터링에 사용할 내일 날짜

        # 가장 최근 발표 시각 구하기
        def get_latest_base(now):
            slots = [2, 5, 8, 11, 14, 17, 20, 23]
            for h in reversed(slots):
                if now.hour >= h:
                    return now.replace(hour=h, minute=0, second=0, microsecond=0)
            return (now - timedelta(days=1)).replace(hour=23, minute=0, second=0, microsecond=0)

        base_dt = get_latest_base(now)
        base_date = base_dt.strftime("%Y%m%d")
        base_time = base_dt.strftime("%H") + "00"

        url = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
        params = {
            'serviceKey': self.kma_key,
            'numOfRows': '700',
            'pageNo': '1',
            'dataType': 'JSON',
            'base_date': base_date,
            'base_time': base_time,
            'nx': '55',
            'ny': '127'
        }

        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            if 'response' in data and 'body' in data['response'] and 'items' in data['response']['body'] and 'item' in data['response']['body']['items']:
                items = data['response']['body']['items']['item']
                df = pd.DataFrame(items)

                # 내일(fcstDate)만 필터링
                df_tomorrow = df[df["fcstDate"] == fcst_date].reset_index(drop=True)
                if df_tomorrow.empty:
                    raise ValueError("API 응답에는 내일 예보 데이터가 없습니다.")
                return df_tomorrow
            else:
                print(f"[ERROR][Weather] 예상치 못한 API 응답 형식: {data}")
                raise ValueError("예상치 못한 API 응답 형식")

        except requests.exceptions.RequestException as e:
            print(f"[ERROR][Weather] API 요청 중 네트워크/HTTP 오류 발생: {e}")
            raise ConnectionError(f"날씨 API 요청 실패: {e}")
        except json.JSONDecodeError as e:
            print(f"[ERROR][Weather] API 응답 JSON 디코딩 오류: {e}. 응답 텍스트: {response.text}")
            raise ValueError(f"날씨 API 응답 디코딩 실패: {e}")
        except Exception as e:
            print(f"[ERROR][Weather] 날씨 데이터 가져오는 중 알 수 없는 오류: {e}")
            raise RuntimeError(f"날씨 데이터 처리 중 오류: {e}")

    def summarize_weather(self, df):
        """기상청 예보 데이터프레임을 요약 텍스트로 변환합니다."""
        grouped = df.groupby('fcstTime')
        summary_lines = []

        sky_map = {'1': '맑음', '3': '구름 많음', '4': '흐림'}
        pty_map = {'0': '강수 없음', '1': '비', '2': '비/눈', '3': '눈', '4': '소나기'}

        for time, group in grouped:
            try:
                time_kor = f"{int(time[:2])}시"
                tmp = group[group['category'] == 'TMP']['fcstValue'].values[0]
                sky = group[group['category'] == 'SKY']['fcstValue'].values[0]
                pty = group[group['category'] == 'PTY']['fcstValue'].values[0]
                pop = group[group['category'] == 'POP']['fcstValue'].values[0]

                line = f"{time_kor}에는 기온 {tmp}도, {sky_map.get(sky, '알 수 없음')}, "
                line += f"{pty_map.get(pty, '알 수 없음')} (강수확률 {pop}%)입니다."
                summary_lines.append(line)
            except IndexError:
                continue

        return "내일의 주요 날씨 요약:\n" + "\n".join(summary_lines)

    def generate_advice(self, summary_text):
        """요약된 날씨 정보를 기반으로 GPT가 간단한 조언을 생성합니다."""
        prompt = f"""
        다음은 내일의 날씨 예보 요약입니다:\n\n{summary_text}\n\n
        이 정보를 기반으로 사용자에게 간단한 한마디 조언을 해줘.
        예: '우산 챙기세요', '더위 조심하세요', '외출에 좋은 날이에요' 등.
        너무 길지 않게 말해줘.
        """

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "너는 친절한 날씨 조언 챗봇이야."},
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content.strip()

    def generate_comment(self, date_str=None):
        """전체 프로세스를 실행하여 내일 날씨 조언을 반환합니다."""
        try:
            df = self.fetch_tomorrow_weather()
            summary = self.summarize_weather(df)
            advice = self.generate_advice(summary)
            return advice
        except (ValueError, ConnectionError, RuntimeError) as e: # fetch_tomorrow_weather에서 발생할 수 있는 예외들을 처리
            print(f"[ERROR][WeatherCommentator] 날씨 조언 생성 실패: {e}")
            return "날씨 정보를 가져올 수 없습니다. 잠시 후 다시 시도해주세요."