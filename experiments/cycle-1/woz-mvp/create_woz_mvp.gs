/**
 * OnePick MS0 Wizard of Oz MVP 생성 스크립트 (Google Apps Script)
 *
 * 만드는 것:
 *   1) 폼 A "할 일 입력"      — 03 §3 In: 할 일 입력, 과목·분야 중요도 (US1, US2)
 *   2) 폼 B "1순위 응답"      — 03 §3 In: 시작했다 / 오늘은 안 함 + 거절 사유 (US4)
 *   3) 스프레드시트           — 응답 시트 2개 + "점수" 시트(03 §1 식) + "오늘의 1순위" 시트
 *
 * 개인정보: 이메일·이름을 받지 않는다. 참가자는 A~H 같은 코드로만 구분한다 (04 §3).
 *
 * 변경 (2026-12-01): 응답 시트를 탭 이름이 아니라 헤더로 찾는다.
 *   환경마다 응답 탭 이름이 달라(설문지 응답 시트1 등) 이름을 고정해 두면 수식이 빈 시트를 읽을 수 있다.
 * 변경 (2026-12-01): 응답 셀을 B2처럼 직접 가리키지 않고 INDEX(열 전체, 행번호)로 읽는다.
 *   폼이 응답 시트에 행을 삽입하면 직접 참조가 한 행씩 밀려 점수 시트가 비어 보이는 문제가 있었다.
 *
 * 처음 만들 때: createWozMvp() 실행.
 * 이미 만든 스프레드시트의 점수 시트만 고칠 때: SS_ID에 주소의 /d/ 와 /edit 사이 값을 넣고 fixScoreSheet() 실행.
 */
const SS_ID = ''; // fixScoreSheet() 용. 예: https://docs.google.com/spreadsheets/d/<이 부분>/edit

function createWozMvp() {
  const ss = SpreadsheetApp.create('OnePick MS0 Wizard of Oz');

  // ---------- 폼 A: 할 일 입력 ----------
  const fa = FormApp.create('OnePick 할 일 입력');
  fa.setDescription('오늘의 1순위를 계산하려면 할 일 1개씩 입력해 주세요. 이름·이메일은 받지 않습니다. 참가자 코드로만 구분합니다.')
    .setCollectEmail(false)
    .setConfirmationMessage('입력되었습니다. 할 일이 여러 개면 같은 코드로 다시 제출해 주세요.');
  fa.addTextItem().setTitle('참가자 코드 (예: A)').setRequired(true);
  fa.addTextItem().setTitle('할 일 이름').setRequired(true);
  fa.addTextItem().setTitle('과목·분야').setRequired(true);
  fa.addDateItem().setTitle('마감일').setRequired(true);
  fa.addTextItem().setTitle('성적 반영 비중(%)')
    .setHelpText('이 할 일이 최종 성적에 반영되는 비율. 0~100. 성적에 반영되지 않으면 0')
    .setValidation(FormApp.createTextValidation().requireNumberBetween(0, 100).build())
    .setRequired(true);
  fa.addTextItem().setTitle('예상 시간(분)')
    .setHelpText('10분 이상. 240분을 넘으면 240으로 계산됩니다')
    .setValidation(FormApp.createTextValidation().requireNumberBetween(10, 1440).build())
    .setRequired(true);
  fa.addMultipleChoiceItem().setTitle('과목·분야 중요도')
    .setHelpText('이 과목·분야가 나에게 얼마나 중요한가')
    .setChoiceValues(['★1 (덜 중요)', '★2 (보통)', '★3 (매우 중요)'])
    .setRequired(true);

  // ---------- 폼 B: 1순위 응답 ----------
  const fb = FormApp.create('OnePick 오늘의 1순위 응답');
  fb.setDescription('추천받은 1순위에 대해 응답해 주세요.').setCollectEmail(false);
  fb.addTextItem().setTitle('참가자 코드 (예: A)').setRequired(true);
  fb.addTextItem().setTitle('추천받은 할 일 이름').setRequired(true);
  fb.addMultipleChoiceItem().setTitle('응답')
    .setChoiceValues(['시작했다', '오늘은 안 함']).setRequired(true);
  fb.addMultipleChoiceItem().setTitle('거절 사유 ("오늘은 안 함"일 때만)')
    .setChoiceValues(['오늘 다른 일이 급함', '비중·중요도가 틀림', '시간이 안 맞음', '하기 싫음', '해당 없음(시작했다)'])
    .setRequired(true);

  // 응답 시트 연결 (탭 이름은 바꾸지 않는다)
  fa.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
  fb.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
  SpreadsheetApp.flush();
  Utilities.sleep(3000); // 응답 시트 생성 대기

  buildScoreSheets_(ss);

  const def = ss.getSheetByName('시트1') || ss.getSheetByName('Sheet1');
  if (def) ss.deleteSheet(def);

  Logger.log('스프레드시트: ' + ss.getUrl());
  Logger.log('폼 A 수정: ' + fa.getEditUrl() + '\n폼 A 응답: ' + fa.getPublishedUrl());
  Logger.log('폼 B 수정: ' + fb.getEditUrl() + '\n폼 B 응답: ' + fb.getPublishedUrl());
}

/** 이미 만든 스프레드시트의 점수 시트 수식을 실제 응답 탭을 기준으로 다시 쓴다. */
function fixScoreSheet() {
  if (!SS_ID) throw new Error('SS_ID에 스프레드시트 ID를 먼저 넣어 주세요.');
  buildScoreSheets_(SpreadsheetApp.openById(SS_ID));
  Logger.log('점수 시트 수식을 다시 썼습니다.');
}

/**
 * 헤더 문구로 응답 시트를 찾는다.
 * 같은 헤더의 탭이 여러 개면 ① 응답 행(2행 이상)이 있는 탭 → ② 마지막 응답이 가장 최근인 탭 순으로 고른다.
 * 어느 탭을 골랐는지, 후보가 몇 개였는지 로그에 남긴다.
 */
function findResponseSheet_(ss, headerOfColumnC) {
  const matches = ss.getSheets().filter(s =>
    s.getLastColumn() >= 3 && String(s.getRange(1, 3).getValue()).trim() === headerOfColumnC);
  Logger.log('헤더 "' + headerOfColumnC + '" 후보 탭: ' +
    (matches.map(s => s.getName() + '(행 ' + s.getLastRow() + ')').join(', ') || '없음'));
  if (matches.length === 0) {
    throw new Error('응답 시트를 찾지 못했습니다 (헤더 "' + headerOfColumnC + '"). 탭 목록: ' +
      ss.getSheets().map(s => s.getName()).join(', '));
  }
  const withData = matches.filter(s => s.getLastRow() >= 2);
  const pool = withData.length ? withData : matches;
  // 응답이 가장 많은 탭 우선, 같으면 이름이 Form 으로 시작하는 탭 우선
  pool.sort((a, b) => (b.getLastRow() - a.getLastRow()) ||
    ((/^Form/i.test(b.getName()) ? 1 : 0) - (/^Form/i.test(a.getName()) ? 1 : 0)));
  Logger.log('→ 사용할 탭: ' + pool[0].getName());
  return pool[0].getName();
}

function buildScoreSheets_(ss) {
  const nameA = findResponseSheet_(ss, '할 일 이름');           // 폼 A 응답 탭
  const nameB = findResponseSheet_(ss, '추천받은 할 일 이름');   // 폼 B 응답 탭

  // ---------- 점수 시트 (03 §1 식) ----------
  const sc = ss.getSheetByName('점수') || ss.insertSheet('점수');
  sc.clear();
  sc.getRange(1, 1, 1, 14).setValues([[
    '참가자', '할 일', '과목·분야', '마감일', '비중(%)', '예상 시간(분)', '중요도',
    '유효 비중', '남은 일수', '미룬 횟수', '미룬 횟수 보정', '중요도 가중치', '시간 보정', '점수'
  ]]).setFontWeight('bold');
  const N = 200; // 최대 행
  const f = [];
  for (let r = 2; r <= N; r++) {
    const g = (expr) => `=IF($A${r}="","",${expr})`;
    // 응답 셀을 'B2'처럼 직접 가리키면, 폼이 응답 시트에 행을 삽입할 때 참조가 한 행씩 밀려 빈 칸을 읽는다.
    // 열 전체에서 행 번호로 가져오면(INDEX) 행 삽입에 영향을 받지 않는다.
    const resp = (col) => `INDEX('${nameA}'!${col}:${col},${r})`;
    f.push([
      `=IF(${resp('B')}="","",${resp('B')})`,
      g(resp('C')),
      g(resp('D')),
      g(resp('E')),
      g(resp('F')),
      g(resp('G')),
      g(resp('H')),
      g(`MAX(E${r},1)`),                                                  // 유효 비중
      g(`MAX(D${r}-TODAY(),1)`),                                          // 남은 일수 (마감 당일·지난 항목은 1)
      g(`COUNTIFS('${nameB}'!B:B,A${r},'${nameB}'!C:C,B${r},'${nameB}'!D:D,"오늘은 안 함")`), // 미룬 횟수
      g(`1+0.1*MIN(J${r},3)`),                                            // 미룬 횟수 보정 1.0~1.3
      g(`IF(LEFT(G${r},2)="★3",1.5,IF(LEFT(G${r},2)="★2",1,0.5))`),       // 중요도 가중치
      g(`1+MIN(F${r},240)/240`),                                          // 시간 보정 1.0~2.0
      g(`H${r}/I${r}*K${r}*L${r}*M${r}`)                                  // 점수
    ]);
  }
  sc.getRange(2, 1, N - 1, 14).setFormulas(f);
  sc.setFrozenRows(1);

  // ---------- 오늘의 1순위 시트 ----------
  const pk = ss.getSheetByName('오늘의 1순위') || ss.insertSheet('오늘의 1순위');
  pk.clear();
  pk.getRange(1, 1, 1, 3).setValues([['참가자', '오늘의 1순위', '한 줄 이유']]).setFontWeight('bold');
  pk.getRange('A2').setFormula('=IFERROR(UNIQUE(FILTER(점수!A2:A200,점수!A2:A200<>"")),"")');
  const pf = [];
  for (let r = 2; r <= 30; r++) {
    const top = `(점수!A$2:A$200=A${r})*(점수!N$2:N$200=MAXIFS(점수!N$2:N$200,점수!A$2:A$200,A${r}))`;
    const pick = (col) => `INDEX(FILTER(점수!${col}$2:${col}$200,${top}),1)`;
    pf.push([
      `=IF(A${r}="","",${pick('B')})`,
      `=IF(A${r}="","","마감 "&${pick('I')}&"일 · 성적 반영 "&${pick('E')}&"% · 중요도 "&LEFT(${pick('G')},2))`
    ]);
  }
  pk.getRange(2, 2, pf.length, 2).setFormulas(pf);
}
