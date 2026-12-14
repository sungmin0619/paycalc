// 기준 수치: 고용노동부 고시 최저임금 (시간급)
var MIN_WAGE = { 2026: 10320, 2027: 10700 };
var WEEKS_PER_MONTH = 365 / 7 / 12; // 약 4.345주

// 주휴시간: 주 15시간 이상일 때 (주 소정근로시간 ÷ 40) × 8, 최대 8시간
function holidayHours(weekly) {
  if (!(weekly >= 15)) return 0;
  return Math.min(weekly, 40) / 40 * 8;
}
// 월 유급시간: (주 소정근로시간 + 주휴시간) × 4.345주, 올림 (주 40시간 → 209시간)
function monthlyPaidHours(weekly) {
  var w = Math.min(weekly, 40);
  return Math.ceil((w + holidayHours(w)) * WEEKS_PER_MONTH - 1e-9);
}
function weeklyHolidayPay(hourly, weekly) {
  return Math.round(holidayHours(weekly) * hourly);
}
function monthlyPay(hourly, weekly) {
  return Math.round(monthlyPaidHours(weekly) * hourly);
}
function hourlyFromMonthly(monthly, weekly) {
  return monthly / monthlyPaidHours(weekly);
}
function won(n) { return Math.round(n).toLocaleString('ko-KR') + '원'; }

if (typeof module !== 'undefined') {
  module.exports = { MIN_WAGE: MIN_WAGE, holidayHours: holidayHours, monthlyPaidHours: monthlyPaidHours,
    weeklyHolidayPay: weeklyHolidayPay, monthlyPay: monthlyPay, hourlyFromMonthly: hourlyFromMonthly };
}
