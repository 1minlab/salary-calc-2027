#!/usr/bin/env node
/**
 * 2027 연봉·월급 실수령액·퇴직금·실업급여 계산기 — 로직·데이터 검증
 * 실행: node mini-apps/salary-calc-2027/tests/check.js
 *      (node 없으면 python3 mini-apps/salary-calc-2027/tests/run_check_quickjs.py)
 */
'use strict';
const fs = require('fs');
const path = require('path');

const HTML_PATH = path.resolve(__dirname, '..', 'index.html');
const html = fs.readFileSync(HTML_PATH, 'utf8');

let pass = 0, fail = 0;
function check(name, cond, detail) {
  if (cond) { pass++; console.log('  ok   ' + name); }
  else { fail++; console.log('  FAIL ' + name + (detail !== undefined ? ' → ' + JSON.stringify(detail) : '')); }
}
function eq(name, actual, expected) {
  check(name + ' = ' + JSON.stringify(expected), JSON.stringify(actual) === JSON.stringify(expected), actual);
}
function near(name, actual, expected, tol) {
  check(name + ' ≈ ' + expected, Math.abs(actual - expected) <= tol, actual);
}

/* ---------- logic-core 추출 ---------- */
const m = html.match(/\/\* logic-core:start[\s\S]*?\*\/([\s\S]*?)\/\* logic-core:end \*\//);
if (!m) { console.error('logic-core block not found'); process.exit(1); }
const core = new Function(m[1] + `
  return { RATES, UNEMP_2027, UNEMP_2026, BENEFIT_DAYS, NPS_MIN, NPS_MAX, MEAL_LIMIT,
    MIN_WAGE_2027, MIN_WAGE_MONTHLY_2027, TAX_ENC, TAX_BASE_10000,
    floor10, floorWon, lookupTax, getTaxTable, calcInsurance, calcSalary,
    parseYMD, daysBetweenYMD, addMonthsYMD, addDaysYMD, fmtYMD,
    calcSeverance, benefitDaysFor, calcUnemployment };
`)();
const {
  RATES, UNEMP_2027, UNEMP_2026, BENEFIT_DAYS, NPS_MIN, NPS_MAX, MEAL_LIMIT,
  MIN_WAGE_2027, MIN_WAGE_MONTHLY_2027, TAX_ENC, TAX_BASE_10000,
  floor10, lookupTax, getTaxTable, calcInsurance, calcSalary,
  parseYMD, daysBetweenYMD, addMonthsYMD, addDaysYMD, fmtYMD,
  calcSeverance, benefitDaysFor, calcUnemployment
} = core;

console.log('\n[1] 2027 공식 상수');
eq('최저임금(2027 시간급)', MIN_WAGE_2027, 10700);
eq('최저임금 월 환산(209시간)', MIN_WAGE_MONTHLY_2027, 2236300);
eq('국민연금 총요율 2027', RATES[2027].npsTotal, 0.10);
eq('국민연금 근로자 2027', RATES[2027].npsEmp, 0.05);
eq('건강보험 총요율 2027', RATES[2027].healthTotal, 0.0719);
eq('건강보험 근로자 2027', RATES[2027].healthEmp, 0.03595);
eq('장기요양 건보료 대비 2027', RATES[2027].ltcRatio, 0.1390);
eq('장기요양 소득 대비 2027', RATES[2027].ltcRate, 0.009994);
eq('고용보험 실업급여 총 2027', RATES[2027].eiTotal, 0.02);
eq('고용보험 근로자 2027', RATES[2027].eiEmp, 0.01);
eq('국민연금 기준소득월액 하한', NPS_MIN, 410000);
eq('국민연금 기준소득월액 상한', NPS_MAX, 6590000);
eq('비과세 식대 한도', MEAL_LIMIT, 200000);
eq('실업급여 2027 하한', UNEMP_2027.floor, 68480);
eq('실업급여 2027 상한', UNEMP_2027.cap, 70568);
eq('실업급여 2027 하한 산식', Math.round(MIN_WAGE_2027 * 8 * 0.8), 68480);
eq('실업급여 2027 상한 산식(원 미만 버림)', Math.floor(MIN_WAGE_2027 * 8 * 1.374 * 0.6), 70568);
eq('2026 국민연금 근로자', RATES[2026].npsEmp, 0.0475);
eq('2026 장기요양 건보료 대비', RATES[2026].ltcRatio, 0.1314);
eq('2026 고용보험 근로자', RATES[2026].eiEmp, 0.009);
eq('2026 최저임금', RATES[2026].minWage, 10320);
eq('2026 실업급여 하한', UNEMP_2026.floor, 66048);
eq('2026 실업급여 상한', UNEMP_2026.cap, 68100);
eq('소정급여일수 50세 미만', BENEFIT_DAYS.under50, [120, 150, 180, 210, 240]);
eq('소정급여일수 50세 이상·장애인', BENEFIT_DAYS.senior, [120, 180, 210, 240, 270]);

console.log('\n[2] 근로소득 간이세액표(2026.2.27 개정) 디코딩');
const tab = getTaxTable();
eq('행 수', tab.los.length, 646);
eq('첫 행 시작(천원)', tab.los[0], 770);
eq('마지막 행 시작(천원)', tab.los[tab.los.length - 1], 9980);
check('열 11개 · 각 646행', tab.cols.length === 11 && tab.cols.every(c => c.length === 646), tab.cols.map(c => c.length));
eq('10,000천원 기준 행(가족 1)', TAX_BASE_10000[0], 1507400);
eq('10,000천원 기준 행(가족 11)', TAX_BASE_10000[10], 960840);
// 법령정보센터 원문 표본과 대조
eq('표본 3,000천원 가족1', lookupTax(3000000, 1, 0), 74350);
eq('표본 3,000천원 가족2', lookupTax(3000000, 2, 0), 56850);
eq('표본 3,000천원 가족4', lookupTax(3000000, 4, 0), 26690);
eq('표본 2,500천원 가족1', lookupTax(2500000, 1, 0), 35600);
eq('표본 3,500천원 가족1', lookupTax(3500000, 1, 0), 127220);
eq('표본 3,500천원 가족4', lookupTax(3500000, 4, 0), 49340);
eq('표본 3,500천원 가족4 자녀2', lookupTax(3500000, 4, 2), 49340 - 45830);
eq('표본 4,000천원 가족1', lookupTax(4000000, 1, 0), 195960);
eq('표본 4,000천원 가족4', lookupTax(4000000, 4, 0), 91670);
eq('표본 4,000천원 가족4 자녀2', lookupTax(4000000, 4, 2), 45840);
eq('표본 5,000천원 가족1', lookupTax(5000000, 1, 0), 335470);
eq('표본 7,000천원 가족1', lookupTax(7000000, 1, 0), 732700);
eq('표본 9,980천원 가족1', lookupTax(9980000, 1, 0), 1503990);
eq('경계 10,000,000원(가족1)', lookupTax(10000000, 1, 0), 1507400);
eq('경계 10,000,001원(가족1)', lookupTax(10000001, 1, 0), 1532400);
eq('경계 14,000,000원(가족1)', lookupTax(14000000, 1, 0), 2904400);
eq('구간 28,000,000원(가족1)', lookupTax(28000000, 1, 0), 1507400 + 6610600);
eq('구간 30,000,000원(가족1)', lookupTax(30000000, 1, 0), 1507400 + 7394600);
eq('구간 30,000,001원(가족1)', lookupTax(30000001, 1, 0), 1507400 + 7394600);
eq('구간 30,001천원 초과 30,002천원', lookupTax(30002000, 1, 0), 1507400 + 7394600 + 800);
eq('구간 45,000,000원(가족1)', lookupTax(45000000, 1, 0), 1507400 + 13394600);
eq('구간 87,000,000원(가족1)', lookupTax(87000000, 1, 0), 1507400 + 31034600);
eq('세금 구간 아래 769,999원', lookupTax(769999, 1, 0), 0);
eq('가족 11명 3,000천원', lookupTax(3000000, 11, 0), 0);
eq('자녀 1명 공제', lookupTax(4000000, 4, 1), 91670 - 20830);
eq('자녀 3명 공제', lookupTax(4000000, 4, 3), 91670 - (45830 + 33330));
eq('자녀 4명 공제(0원 하한)', lookupTax(4000000, 4, 4), 0);
// 구간 경계 단조성
let monoOk = true, monoBad = null;
for (let fam = 1; fam <= 11; fam++) {
  let prev = -1;
  for (let w = 770000; w < 10000000; w += 1000) {
    const t = lookupTax(w, fam, 0);
    if (t < prev) { monoOk = false; monoBad = [fam, w, prev, t]; break; }
    prev = t;
  }
  if (!monoOk) break;
}
check('월급여 770만원 미만~1,000만원 구간 세액 단조 증가(전 가족수)', monoOk, monoBad);

console.log('\n[3] 연봉·월급 실수령액 대표 케이스 (식대 20만·가족 1·자녀 0·100%)');
let r = calcSalary({ monthlyGross: 2236300, mealAllowance: 200000, family: 1, children: 0, rate: 1, year: 2027 });
eq('최저임금 월 2,236,300 식대 20만 → 국민연금', r.nps, 101810);
eq('최저임금 → 건강보험', r.health, 73200);
eq('최저임금 → 장기요양', r.ltc, 10170);
eq('최저임금 → 고용보험', r.ei, 20360);
eq('최저임금 → 소득세', r.tax, 20490);
eq('최저임금 → 지방소득세', r.local, 2040);
eq('최저임금 → 월 실수령액', r.net, 2008230);

r = calcSalary({ monthlyGross: 2236300, mealAllowance: 0, family: 1, children: 0, rate: 1, year: 2027 });
eq('최저임금 식대 0 → 소득세', r.tax, 26910);
eq('최저임금 식대 0 → 월 실수령액', r.net, 1980970);

r = calcSalary({ monthlyGross: Math.round(35000000 / 12), mealAllowance: 200000, family: 1, children: 0, rate: 1, year: 2027 });
eq('연봉 3,500만 → 월 급여', r.gross, 2916667);
eq('연봉 3,500만 → 과세 월급여', r.taxable, 2716667);
eq('연봉 3,500만 → 4대보험 합계', r.insTotal, 274220);
eq('연봉 3,500만 → 소득세', r.tax, 49100);
eq('연봉 3,500만 → 월 실수령액', r.net, 2588437);

r = calcSalary({ monthlyGross: Math.round(50000000 / 12), mealAllowance: 200000, family: 1, children: 0, rate: 1, year: 2027 });
eq('연봉 5,000만 → 국민연금', r.nps, 198330);
eq('연봉 5,000만 → 건강보험', r.health, 142600);
eq('연봉 5,000만 → 장기요양', r.ltc, 19820);
eq('연봉 5,000만 → 고용보험', r.ei, 39660);
eq('연봉 5,000만 → 소득세', r.tax, 190620);
eq('연봉 5,000만 → 지방소득세', r.local, 19060);
eq('연봉 5,000만 → 총 공제', r.deduction, 610090);
eq('연봉 5,000만 → 월 실수령액', r.net, 3556577);

r = calcSalary({ monthlyGross: Math.round(70000000 / 12), mealAllowance: 200000, family: 1, children: 0, rate: 1, year: 2027 });
eq('연봉 7,000만 → 국민연금', r.nps, 281660);
eq('연봉 7,000만 → 건강보험', r.health, 202510);
eq('연봉 7,000만 → 장기요양', r.ltc, 28140);
eq('연봉 7,000만 → 고용보험', r.ei, 56330);
eq('연봉 7,000만 → 소득세', r.tax, 422420);
eq('연봉 7,000만 → 월 실수령액', r.net, 4800033);

// 가족·자녀·원천징수 비율
r = calcSalary({ monthlyGross: Math.round(50000000 / 12), mealAllowance: 200000, family: 4, children: 2, rate: 1, year: 2027 });
eq('연봉 5,000만 가족4 자녀2 → 소득세', r.tax, 42420);
eq('연봉 5,000만 가족4 자녀2 → 월 실수령액', r.net, 3719597);
r = calcSalary({ monthlyGross: Math.round(50000000 / 12), mealAllowance: 200000, family: 1, children: 0, rate: 0.8, year: 2027 });
eq('원천징수 80% → 소득세', r.tax, 152490);
eq('원천징수 80% → 지방소득세', r.local, 15240);
eq('원천징수 80% → 월 실수령액', r.net, 3598527);
r = calcSalary({ monthlyGross: Math.round(50000000 / 12), mealAllowance: 200000, family: 1, children: 0, rate: 1.2, year: 2027 });
eq('원천징수 120% → 소득세', r.tax, 228740);
eq('원천징수 120% → 월 실수령액', r.net, 3514647);

// 국민연금 상한, 10,000,000 경계
r = calcSalary({ monthlyGross: 10000000, mealAllowance: 0, family: 1, children: 0, rate: 1, year: 2027 });
eq('월 1,000만 → 국민연금 상한 적용', r.nps, 329500);
eq('월 1,000만 → 소득세(10,000천원 행)', r.tax, 1507400);
eq('월 1,000만 → 지방소득세', r.local, 150740);
eq('월 1,000만 → 월 실수령액', r.net, 7502890);
r = calcSalary({ monthlyGross: 15000000, mealAllowance: 0, family: 1, children: 0, rate: 1, year: 2027 });
eq('월 1,500만 → 국민연금 상한 유지', r.nps, 329500);
eq('월 1,500만 → 건강보험', r.health, 539250);

// 비과세 식대 한도
r = calcSalary({ monthlyGross: 3000000, mealAllowance: 300000, family: 1, children: 0, rate: 1, year: 2027 });
eq('식대 30만 → 비과세 20만만 인정', r.exempt, 200000);
eq('식대 30만 → 과세 월급여 280만', r.taxable, 2800000);

// 2026년 대비 변화
const cur = calcSalary({ monthlyGross: Math.round(50000000 / 12), mealAllowance: 200000, family: 1, children: 0, rate: 1, year: 2027 });
const old = calcSalary({ monthlyGross: Math.round(50000000 / 12), mealAllowance: 200000, family: 1, children: 0, rate: 1, year: 2026 });
eq('2027-2026 국민연금 차이', cur.nps - old.nps, 9920);
eq('2027-2026 장기요양 차이', cur.ltc - old.ltc, 1090);
eq('2027-2026 고용보험 차이', cur.ei - old.ei, 3960);
eq('2027-2026 월 실수령액 차이', cur.net - old.net, -14970);

console.log('\n[4] 퇴직금');
eq('날짜 파싱', JSON.stringify(parseYMD('2027-01-01')), JSON.stringify({ y: 2027, m: 1, d: 1 }));
eq('잘못된 날짜', parseYMD('2026-02-30'), null);
eq('3개월 전(12/31)', fmtYMD(addMonthsYMD(parseYMD('2026-12-31'), -3)), '2026-09-30');
eq('3개월 전(5/31 → 2월 말)', fmtYMD(addMonthsYMD(parseYMD('2027-05-31'), -3)), '2027-02-28');
eq('하루 더하기', fmtYMD(addDaysYMD(parseYMD('2026-12-31'), 1)), '2027-01-01');
eq('일수 차이', daysBetweenYMD(parseYMD('2026-09-30'), parseYMD('2026-12-31')), 92);

let sv = calcSeverance({ join: '2026-01-01', leave: '2026-12-31', monthlyWage: 3000000, bonus3m: 0, leaveAllowance3m: 0 });
eq('퇴직금 1년(2026) → 재직일수', sv.serviceDays, 365);
eq('퇴직금 1년 → 3개월 총일수', sv.periodDays, 92);
eq('퇴직금 1년 → 3개월 임금총액', sv.total3m, 9000000);
near('퇴직금 1년 → 1일 평균임금', sv.avgDaily, 97826.0869565, 0.0001);
eq('퇴직금 1년 → 세전 퇴직금', sv.pay, 2934782);
eq('퇴직금 1년 → 대상 여부', sv.eligible, true);

sv = calcSeverance({ join: '2024-01-01', leave: '2026-12-31', monthlyWage: 3000000, bonus3m: 0, leaveAllowance3m: 0 });
eq('퇴직금 3년(2024~2026) → 재직일수(윤년 포함)', sv.serviceDays, 1096);
eq('퇴직금 3년 → 세전 퇴직금', sv.pay, 8812388);

sv = calcSeverance({ join: '2024-01-01', leave: '2026-12-31', monthlyWage: 3500000, bonus3m: 0, leaveAllowance3m: 0 });
eq('퇴직금 3년 월 350만 → 세전 퇴직금', sv.pay, 10281119);
sv = calcSeverance({ join: '2024-01-01', leave: '2026-12-31', monthlyWage: 3500000, bonus3m: 3500000, leaveAllowance3m: 0 });
eq('상여금 350만 반영액(3/12)', Math.round(sv.bonusRef), 875000);
eq('상여금 포함 3개월 임금총액', sv.total3m, 11375000);
eq('상여금 포함 퇴직금', sv.pay, 11137879);
sv = calcSeverance({ join: '2024-01-01', leave: '2026-12-31', monthlyWage: 3500000, bonus3m: 0, leaveAllowance3m: 1200000 });
eq('연차수당 120만 반영액(3/12)', sv.leaveRef, 300000);

sv = calcSeverance({ join: '2026-06-01', leave: '2026-12-31', monthlyWage: 3000000, bonus3m: 0, leaveAllowance3m: 0 });
eq('1년 미만 → 퇴직금 0', sv.pay, 0);
eq('1년 미만 → 대상 아님', sv.eligible, false);
sv = calcSeverance({ join: '2026-12-31', leave: '2026-01-01', monthlyWage: 3000000, bonus3m: 0, leaveAllowance3m: 0 });
eq('퇴사일이 입사일보다 빠름 → 오류', sv.ok, false);
eq('날짜 누락 → 오류', calcSeverance({ join: '', leave: '2026-12-31' }).ok, false);
sv = calcSeverance({ join: '2027-03-01', leave: '2027-05-31', monthlyWage: 3000000, bonus3m: 0, leaveAllowance3m: 0 });
eq('3개월 총일수(3~5월)', sv.periodDays, 92);
eq('최근 3개월 시작일 표시', sv.periodStart, '2027-03-01');

console.log('\n[5] 실업급여 (2027.1.1 이후 이직 · 1일 8시간 · 3개월 92일)');
let un = calcUnemployment({ avgMonthly: 1000000, age: 35, periodIdx: 2, disabled: false, days3: 92 });
eq('하한 케이스 → 1일액', un.daily, 68480);
eq('하한 케이스 → 구간', un.bound, 'low');
eq('하한 케이스 → 소정급여일수(35세 3~5년)', un.benefitDays, 180);
eq('하한 케이스 → 총액', un.total, 12326400);
eq('하한 케이스 → 30일 환산', un.monthly30, 2054400);

un = calcUnemployment({ avgMonthly: 3500000, age: 35, periodIdx: 2, disabled: false, days3: 92 });
check('월 350만(60%=68,478) → 하한 68,480 적용', un.daily === 68480 && un.bound === 'low', un);

un = calcUnemployment({ avgMonthly: 3600000, age: 35, periodIdx: 2, disabled: false, days3: 92 });
eq('계산식 구간(월 360만) → 1일액', un.daily, 70434);
eq('계산식 구간 → 구간', un.bound, 'calc');
eq('계산식 구간 → 총액', un.total, 12678120);

un = calcUnemployment({ avgMonthly: 5000000, age: 35, periodIdx: 2, disabled: false, days3: 92 });
eq('상한 케이스 → 1일액', un.daily, 70568);
eq('상한 케이스 → 구간', un.bound, 'high');
eq('상한 케이스 → 총액', un.total, 12702240);

un = calcUnemployment({ avgMonthly: 5000000, age: 55, periodIdx: 4, disabled: false, days3: 92 });
eq('만 55세 10년 이상 → 소정급여일수', un.benefitDays, 270);
eq('만 55세 10년 이상 → 총액', un.total, 19053360);
un = calcUnemployment({ avgMonthly: 5000000, age: 49, periodIdx: 4, disabled: false, days3: 92 });
eq('만 49세 10년 이상 → 소정급여일수', un.benefitDays, 240);
eq('만 49세 10년 이상 → 총액', un.total, 16936320);
un = calcUnemployment({ avgMonthly: 3000000, age: 30, periodIdx: 1, disabled: true, days3: 92 });
eq('장애인 30세 1~3년 → 소정급여일수', un.benefitDays, 180);
eq('장애인 30세 → 50세 이상 기준 적용', un.senior, true);
eq('장애인 30세 → 총액', un.total, 12326400);
eq('50세 경계(49세)', benefitDaysFor(49, 0, false), 120);
eq('50세 경계(50세)', benefitDaysFor(50, 0, false), 120);
eq('50세 경계(50세, 1~3년)', benefitDaysFor(50, 1, false), 180);
eq('피보험기간 구간 5개', [0, 1, 2, 3, 4].map(i => benefitDaysFor(30, i, false)), [120, 150, 180, 210, 240]);
un = calcUnemployment({ avgMonthly: 3600000, age: 35, periodIdx: 2, disabled: false, days3: 90 });
eq('3개월 총일수 90일 → 기초일액', Math.round(un.baseDaily), 120000);
eq('3개월 총일수 90일 → 60%', Math.round(un.sixty), 72000);
eq('3개월 총일수 90일 → 상한 적용', un.daily, 70568);

console.log('\n[6] HTML 구조·링크·표기 검사');
check('단일 파일: 외부 script 없음', !/<script[^>]+\bsrc=/i.test(html));
check('단일 파일: 외부 stylesheet 없음', !/<link[^>]+rel=["']stylesheet["']/i.test(html) && !/@import\s+url/i.test(html));
check('단일 파일: 외부 이미지 없음', !/<img\b/i.test(html));
check('CDN 도메인 미사용', !/(cdn\.|unpkg|jsdelivr|cdnjs|googleapis|gstatic|fonts\.google)/i.test(html));
eq('탭 3개', (html.match(/role="tab"/g) || []).length, 3);
eq('패널 3개', (html.match(/role="tabpanel"/g) || []).length, 3);
check('필수 결과 ID 존재', ['salNet','sevPay','unempTotal','salNps','salTax','salDed','sevAvg','unempDaily','unempBound','daysTable'].every(id => new RegExp('id="' + id + '"').test(html)));
check('placeholder 치환 완료', html.indexOf('__TAX_ENC__') < 0 && TAX_ENC.length > 20000 && /^[0-9a-z,|]+$/.test(TAX_ENC), TAX_ENC.length);
check('title에 2027·실수령액·퇴직금·실업급여', /<title>[^<]*2027[^<]*실수령액[^<]*퇴직금[^<]*실업급여/.test(html));
check('og:image 설정', html.includes('https://1minlab.github.io/salary-calc-2027/og.png'));
check('canonical 설정', html.includes('<link rel="canonical" href="https://1minlab.github.io/salary-calc-2027/">'));
check('푸터 저작권 문구', /© 2027\s*<a[^>]+1minlab-hub[^>]*>1minlab<\/a>\s*·\s*<a[^>]+github\.com\/1minlab[^>]*>GitHub<\/a>\s*·\s*<a[^>]+instagram\.com\/oneul1mineng[^>]*>Instagram<\/a>/.test(html));
check('관련 링크: 연말정산 간이 계산기', html.includes('https://1minlab.github.io/yearend-tax-calc/'));
check('관련 링크: 1월 혜택 필터(200 주소)', html.includes('https://1minlab.github.io/benefit-filter-2027/'));
check('관련 링크: 크몽 전자책 2종(200 주소)', html.includes('https://kmong.com/self-marketing/961568/j9PqBYVgxt') && html.includes('https://kmong.com/self-marketing/1006689/qEWNgo1c9G'));
const PRIVATE_WORDS = ['\uC11C\uD604\uCCA0', '\uD604\uCCA0', String.fromCharCode(106, 111, 115, 101, 112, 104, 115, 101, 111)];
check('실명·개인계정 미노출', !PRIVATE_WORDS.some(w => html.toLowerCase().includes(w.toLowerCase())));
check('공식 수치 화면 표기', ['10,700', '7.19%', '13.90%', '68,480', '70,568', '2026.2.27', '간이세액표'].every(s => html.includes(s)));
check('미확정 사항 안내 문구', html.includes('공표 전') && html.includes('확인 필요') && html.includes('법 개정 전'));
const linkOk = ['https://www.4insure.or.kr/pbiz/feii/inscIntroView.do','https://law.go.kr/LSW/flDownload.do?flSeq=162006783','https://www.korea.kr/news/policyNewsView.do?newsId=148978926','https://www.minimumwage.go.kr/customer/news/view.do?bultnId=4774','https://github.com/1minlab','https://www.instagram.com/oneul1mineng/','https://1minlab.github.io/1minlab-hub/'].every(u => html.includes(u));
check('공식 출처·푸터 링크 URL 포함', linkOk);
check('lang=ko · data-wide', /<html lang="ko" data-wide>/.test(html));
check('세로 넘침 방지 CSS(data-wide 레이아웃)', html.includes('@media (min-width: 900px)') && html.includes('min-width:0'));

console.log('\n========================================');
console.log('PASS ' + pass + ' / FAIL ' + fail);
if (fail > 0) process.exit(1);
