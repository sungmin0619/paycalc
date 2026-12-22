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
// ── 주택 중개보수 상한 ──
// 기준: 서울특별시·경기도 「주택 중개보수 등에 관한 조례」 별표 1 (공인중개사법 시행규칙 별표 1의 상한요율과 같음, 2021-10-19 이후 계약)
// [거래금액 미만(원), 상한요율(1천분의 N), 한도액(원, 없으면 0)]
var BROKERAGE = {
  sale:  [[5e7, 6, 250000], [2e8, 5, 800000], [9e8, 4, 0], [12e8, 5, 0], [15e8, 6, 0], [Infinity, 7, 0]],
  lease: [[5e7, 5, 200000], [1e8, 4, 300000], [6e8, 3, 0], [12e8, 4, 0], [15e8, 5, 0], [Infinity, 6, 0]]
};
// 월세 거래금액: 보증금 + 월세 × 100. 그 합계가 5천만원 미만이면 보증금 + 월세 × 70 (시행규칙 제20조제5항)
function leaseAmount(deposit, monthly) {
  var a = deposit + monthly * 100;
  return a < 5e7 ? deposit + monthly * 70 : a;
}
// kind: 'sale'(매매·교환) 또는 'lease'(임대차 등). amount: 거래금액(원). 한쪽 당사자가 내는 상한액.
function brokerageFee(kind, amount) {
  var rows = BROKERAGE[kind];
  for (var i = 0; i < rows.length; i++) {
    if (amount < rows[i][0]) {
      var raw = Math.floor(amount * rows[i][1] / 1000), cap = rows[i][2];
      return { permille: rows[i][1], cap: cap, capped: cap > 0 && raw > cap, fee: cap > 0 ? Math.min(raw, cap) : raw };
    }
  }
}
// ── 전월세 전환 (법정 전환율 상한) ──
// 기준: 주택임대차보호법 제7조의2, 같은 법 시행령 제9조(시행 2026-07-01본). 상한 = 연 1할(10%)과 '한국은행 기준금리 + 연 2%' 중 낮은 비율
// 기준금리: 한국은행 2026-11-26 결정 연 3.25%. 한국은행이 바꾸면 baseRate와 각 페이지 하단 문구를 함께 고친다.
var CONVERSION = { fixedBp: 1000, addBp: 200, baseRate: 3.25, baseRateDate: '2026-11-26' };
// 법정 전환율 상한(만분율). basePct: 기준금리(연 %)
function conversionCapBp(basePct) {
  return Math.min(CONVERSION.fixedBp, Math.round(basePct * 100) + CONVERSION.addBp);
}
// 보증금 amount원을 월세로 돌릴 때 월세 상한(원 미만 버림). 넘을 수 없는 금액이라 버림한다.
function monthlyRentCap(amount, basePct) {
  return Math.floor(amount * conversionCapBp(basePct) / 10000 / 12 + 1e-6);
}
// 실제 전환율(연 %): 월세 × 12 ÷ 전환 보증금 × 100
function conversionRatePct(amount, monthly) {
  return monthly * 12 / amount * 100;
}
// 월세 monthly원을 같은 비율로 보증금으로 환산한 금액(원 미만 버림). 법이 정한 상한이 아니라 참고값.
function depositFromRent(monthly, basePct) {
  return Math.floor(monthly * 12 * 10000 / conversionCapBp(basePct) + 1e-6);
}
function won(n) { return Math.round(n).toLocaleString('ko-KR') + '원'; }

if (typeof module !== 'undefined') {
  module.exports = { MIN_WAGE: MIN_WAGE, holidayHours: holidayHours, monthlyPaidHours: monthlyPaidHours,
    weeklyHolidayPay: weeklyHolidayPay, monthlyPay: monthlyPay, hourlyFromMonthly: hourlyFromMonthly,
    BROKERAGE: BROKERAGE, leaseAmount: leaseAmount, brokerageFee: brokerageFee,
    CONVERSION: CONVERSION, conversionCapBp: conversionCapBp, monthlyRentCap: monthlyRentCap,
    conversionRatePct: conversionRatePct, depositFromRent: depositFromRent };
}
