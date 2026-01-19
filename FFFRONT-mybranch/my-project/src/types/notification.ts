// src/types/notification.ts
export interface NotificationType {
  id: number | string;
  message: string;
  type: 'info' | 'success' | 'warning' | 'error' | 'image_consent';
  title?: string;
  image_path?: string;
  badge?: string;
  timestamp?: string;
}

// ✅ 이거 추가 (이유: 모듈이 빈 모듈로 취급되지 않게 하기 위해)
export const __dummy = true;
