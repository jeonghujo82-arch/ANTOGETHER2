interface Event {
  id: string;
  title: string;
  startDate: Date;
  endDate: Date;
  startTime: string;
  endTime: string;
  color: string;
  calendarId: string;
  image_path?: string;
}

export const getDaysInMonth = (date: Date) => {
  return new Date(date.getFullYear(), date.getMonth() + 1, 0).getDate();
};

export const getFirstDayOfMonth = (date: Date) => {
  return new Date(date.getFullYear(), date.getMonth(), 1).getDay();
};

export const formatYear = (date: Date) => {
  return date.getFullYear();
};

export const formatMonth = (date: Date) => {
  return date.getMonth() + 1; // 월을 숫자로만 반환 (1~12)
};

export const getYearOptions = (currentDate: Date) => {
  const currentYear = currentDate.getFullYear();
  const years = [];
  for (let i = currentYear - 5; i <= currentYear + 5; i++) {
    years.push(i);
  }
  return years;
};

export const getMonthOptions = () => {
  return Array.from({ length: 12 }, (_, i) => i);
};

export const getEventsForDate = (date: number, currentDate: Date, events: Event[], calendarId: string) => {
  const targetDate = new Date(currentDate.getFullYear(), currentDate.getMonth(), date);
  targetDate.setHours(0, 0, 0, 0);

  return events.filter(event => {
    // 캘린더 ID로 필터링 추가
    if (event.calendarId !== calendarId) return false;

    if (!event || !event.startDate || !event.endDate) {
      return false;
    }

    const eventStartDate = new Date(event.startDate);
    eventStartDate.setHours(0, 0, 0, 0);

    const eventEndDate = new Date(event.endDate);
    eventEndDate.setHours(0, 0, 0, 0);

    return targetDate >= eventStartDate && targetDate <= eventEndDate;
  });
};