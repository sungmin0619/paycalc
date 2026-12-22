// 계산기 산식 검산. 실행: node checks/calc_test.js
var c = require('../assets/calc.js'), assert = require('assert'), n = 0;
function eq(a, b, msg) { assert.deepStrictEqual(a, b, msg); n++; }
var fee = function (k, a) { return c.brokerageFee(k, a).fee; };

// 급여: 고시 월 환산액
eq(c.monthlyPay(10700, 40), 2236300); eq(c.monthlyPay(10320, 40), 2156880);
eq(c.monthlyPaidHours(40), 209); eq(c.holidayHours(14), 0); eq(c.holidayHours(20), 4);

// 중개보수 매매: 국토교통부 2021년 개편 자료의 예시(9억 450만, 12억 720만, 15억 1,050만)
eq(fee('sale', 9e8), 4500000); eq(fee('sale', 12e8), 7200000); eq(fee('sale', 15e8), 10500000);
// 구간 경계: '이상 ~ 미만'
eq(fee('sale', 89999e4), 3599960); eq(fee('sale', 2e8), 800000); eq(fee('sale', 6e8), 2400000);
eq(fee('sale', 119999e4), 5999950); eq(fee('sale', 149999e4), 8999940);
// 한도액: 4천만×0.6%=24만(한도 25만 이내), 4,999만×0.6%=29.994만→25만, 1.8억×0.5%=90만→80만, 5천만×0.5%=25만
eq(fee('sale', 4e7), 240000); eq(fee('sale', 4999e4), 250000); eq(c.brokerageFee('sale', 4999e4).capped, true);
eq(fee('sale', 18e7), 800000); eq(fee('sale', 5e7), 250000); eq(fee('sale', 16e7), 800000); eq(fee('sale', 15e7), 750000);
// 임대차: 6억 전세 240만(개편 자료 예시), 3억 90만, 경계와 한도
eq(fee('lease', 6e8), 2400000); eq(fee('lease', 3e8), 900000); eq(fee('lease', 59999e4), 1799970);
eq(fee('lease', 4e7), 200000); eq(fee('lease', 3e7), 150000); eq(fee('lease', 5e7), 200000);
eq(fee('lease', 9e7), 300000); eq(fee('lease', 7e7), 280000); eq(fee('lease', 1e8), 300000);
eq(fee('lease', 12e8), 6000000); eq(fee('lease', 15e8), 9000000);
// 월세 환산: 1천만/50만 → 6천만(×100). 500만/40만 → 4,500만 < 5천만이므로 ×70 → 3,300만. 2천만/30만 → 정확히 5천만(×100 유지)
eq(c.leaseAmount(1e7, 5e5), 6e7); eq(c.leaseAmount(5e6, 4e5), 33e6); eq(c.leaseAmount(2e7, 3e5), 5e7);
eq(fee('lease', c.leaseAmount(5e6, 4e5)), 165000); eq(fee('lease', c.leaseAmount(1e7, 5e5)), 240000);
// 요율표 구조: 구간이 오름차순이고 마지막은 상한 없음
['sale', 'lease'].forEach(function (k) { var r = c.BROKERAGE[k];
  for (var i = 1; i < r.length; i++) assert(r[i][0] > r[i - 1][0]); eq(r[r.length - 1][0], Infinity); eq(r.length, 6); });
// 전월세 전환: 법정 전환율 상한 = min(10%, 기준금리 + 2%)
eq(c.conversionCapBp(3.25), 525); eq(c.conversionCapBp(0.5), 250); eq(c.conversionCapBp(3), 500);
eq(c.conversionCapBp(8), 1000); eq(c.conversionCapBp(8.25), 1000); eq(c.conversionCapBp(7.75), 975); eq(c.conversionCapBp(0), 200);
eq(c.CONVERSION.baseRate, 3.25);
// 국토교통부 2020년 개정 설명 예시: 2억 × 2.5% = 500만 ÷ 12 = 약 42만(416,666원). 개정 전 4%는 약 67만(666,666원)
eq(c.monthlyRentCap(2e8, 0.5), 416666); eq(Math.round(c.monthlyRentCap(2e8, 0.5) / 1e4), 42);
eq(Math.floor(2e8 * 0.04 / 12), 666666);
// 현재 기준금리 3.25% → 5.25%: 1억 → 연 525만 ÷ 12 = 437,500원. 5천만 → 218,750원. 3억 → 1,312,500원
eq(c.monthlyRentCap(1e8, 3.25), 437500); eq(c.monthlyRentCap(5e7, 3.25), 218750); eq(c.monthlyRentCap(3e8, 3.25), 1312500);
// 10% 상한 구간: 기준금리 9% → 10%. 1억 → 833,333원
eq(c.monthlyRentCap(1e8, 9), 833333); eq(c.monthlyRentCap(12e6, 8), 100000);
// 실제 전환율: 1억을 월 50만으로 → 6%. 1억을 437,500원으로 → 5.25%
eq(c.conversionRatePct(1e8, 5e5), 6); eq(c.conversionRatePct(1e8, 437500), 5.25);
// 월세 → 보증금 환산(참고값): 437,500원 → 1억. 50만 → 114,285,714원
eq(c.depositFromRent(437500, 3.25), 1e8); eq(c.depositFromRent(5e5, 3.25), 114285714);
// 왕복: 상한 월세를 다시 보증금으로 돌리면 원래 금액 이하이고 차이는 240원 미만
[1e7, 33e6, 123456789, 5e8].forEach(function (a) { var d = c.depositFromRent(c.monthlyRentCap(a, 3.25), 3.25); assert(d <= a && a - d < 240, a + ' ' + d); n++; });
console.log('통과 ' + n + '건');
