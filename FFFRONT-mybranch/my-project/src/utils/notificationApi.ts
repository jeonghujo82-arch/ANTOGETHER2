// 백엔드 API 통신을 위한 유틸리티 함수들


export const fetchNotifications = async (calendarId?: string) => {
  try {
    let url = '/api/notifications';
    if (calendarId) {
      url += `?calendar_id=${calendarId}`;
    }
    
    const result = await fetch(url, {
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      }
    });
    
    if (!result.ok) {
      throw new Error('알림 가져오기 실패');
    }
    
    const data = await result.json();
    if (!Array.isArray(data)) {
      console.warn('API returned non-array data for notifications, wrapping in array.');
      return [data]; // Wrap single object in array if API sometimes returns single object
    }
    return data;
  } catch (error) {
    console.error('알림 가져오기 중 오류:', error);
    // 목 데이터 반환 (개발용) - Now an array of NotificationType
    return [{
      id: 1,
      title: '오늘의 알림',
      message: `현재 날씨는 맑음, 기온 25도입니다. ☀️\n\n지난 주에는 '팀 게임 대회' 일정이 있었습니다.`, 
      type: 'info',
      badge: '새 소식',
      timestamp: new Date().toISOString(),
      image_path: "C:\\FFFRONT-mybranchi (3)\\FFFRONT-mybranchi\\image_extract\\images\\IMG_6284.jpeg"
    }];
  }
};

// AI 알람 호출 API (App.tsx에서 복사해옴)
async function apiAiAlarmImageAnalysis(alarmData: {
  image_path: string;
}) {
  const res = await fetch('http://localhost:5000/api/ai/alarms/photo', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(alarmData),
  });
  if (!res.ok) {
    throw new Error(`HTTP error! status: ${res.status}`);
  }
  return res.json();
}

export const sendNotificationResponse = async (notificationId: string, response: 'yes' | 'no', notificationData: any) => {
  try {
    // 알림 응답 백엔드 전송 (기존 로직)
    const result = await fetch('/api/notifications/respond', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('token')}` // 인증 토큰
      },
      body: JSON.stringify({
        notificationId,
        response,
        timestamp: new Date().toISOString()
      })
    });
    
    if (!result.ok) {
      throw new Error('응답 전송 실패');
    }
    
    // 사진 첨부 동의 알림인 경우 추가 로직
    if (notificationData.type === 'image_consent' && response === 'yes') {
      console.log("사진 첨부 동의 알림에 '예' 응답, 이미지 분석 시작...");
      console.log("notificationData.type:", notificationData.type);
      console.log("notificationData.image_path:", notificationData.image_path);

      if (notificationData.image_path) {
        try {
          const imageAnalysisResult = await apiAiAlarmImageAnalysis({ image_path: notificationData.image_path });
          console.log("이미지 분석 API 호출 결과:", imageAnalysisResult);

          let reason = "알 수 없는 이유";
          let message = "";

          // 결과가 배열인 경우
          if (Array.isArray(imageAnalysisResult) && imageAnalysisResult.length > 0) {
            reason = imageAnalysisResult[0].reason || reason;
            message = imageAnalysisResult[0].message || "";
          } else if (typeof imageAnalysisResult === 'object' && imageAnalysisResult !== null) {
            // 결과가 객체인 경우
            reason = imageAnalysisResult.reason || reason;
            message = imageAnalysisResult.message || "";
          }

          if (reason === "사진 감지 및 일정 일치") {
            alert("사진이 일정에 성공적으로 기록되었습니다!");
          } else {
            alert(`사진 기록 실패: ${message || reason}`);
          }

        } catch (imageAnalysisError) {
          console.error("이미지 분석 API 호출 중 오류:", imageAnalysisError);
          alert("이미지 분석 중 예기치 못한 오류가 발생했습니다.");
        }
      } else {
        console.warn("image_path가 존재하지 않습니다.");
        alert("사진 경로가 없어 첨부할 수 없습니다.");
      }
    }

    return await result.json();
  } catch (error) {
    console.error('알림 응답 전송 중 오류:', error);
    throw error;
  }
};