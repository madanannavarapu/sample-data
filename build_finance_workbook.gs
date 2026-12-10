// Finance & Investment Dashboard — Google Sheets workbook builder
// Run: Extensions > Apps Script > paste this file > Run > buildFinanceWorkbook
// Requires no libraries. Sets locale to en_IN so ₹ + lakh grouping work natively.

function buildFinanceWorkbook() {
  const ss = SpreadsheetApp.create('Finance & Investment Dashboard');

  // Indian lakh grouping baked into the format so it works without setLocale
  const INR = '₹#,##,##0';
  const PCT = '0.0000%';
  const DATE = 'yyyy-mm-dd';

  // Rename default sheet, then create the rest
  const settings = ss.getSheets()[0];
  settings.setName('Settings');
  const registry = ss.insertSheet('Partner Registry');
  const schedule = ss.insertSheet('Payment Schedule');
  const budget = ss.insertSheet('Budget Breakdown');
  const expense = ss.insertSheet('Expense Tracker');
  const dashboard = ss.insertSheet('Dashboard');

  // ---------- Settings ----------
  settings.getRange('A1:B5').setValues([
    ['Setting', 'Value'],
    ['Total Project Budget', 7000000],
    ['Currency', 'INR'],
    ['Project Start Date', ''],
    ['Project End Date', '']
  ]);
  settings.getRange('A1:B1').setFontWeight('bold');
  settings.getRange('B2').setNumberFormat(INR);
  settings.getRange('A1').setBackground('#EFEFEF');

  // ---------- Partner Registry ----------
  registry.getRange('A1:I1').setValues([['Partner ID', 'Partner Name', 'Contact Email',
    'Contribution Commitment', 'Ownership Percentage', 'Total Amount Paid',
    'Outstanding Amount', 'Partner Status', 'Notes']]);
  registry.getRange('A1:I1').setFontWeight('bold');
  registry.getRange('A2:I5').setValues([
    ['P001', 'Partner A', '', 2000000, '', '', '', '', ''],
    ['P002', 'Partner B', '', 2000000, '', '', '', '', ''],
    ['P003', 'Partner C', '', 2000000, '', '', '', '', ''],
    ['P004', 'Partner D', '', 1000000, '', '', '', '', '']
  ]);
  for (let r = 2; r <= 5; r++) {
    registry.getRange(r, 5).setFormula(`=IFERROR(D${r}/Settings!$B$2,0)`);
    registry.getRange(r, 6).setFormula(`=SUMIF('Payment Schedule'!$B$2:$B$1000,B${r},'Payment Schedule'!$G$2:$G$1000)`);
    registry.getRange(r, 7).setFormula(`=MAX(0,D${r}-F${r})`);
    registry.getRange(r, 8).setFormula(`=IF(D${r}="","",IF(F${r}>=D${r},"Fully Paid",IF(F${r}>0,"Partially Paid","Not Paid")))`);
  }
  registry.getRange('A7').setValue('Total');
  registry.getRange('D7').setFormula('=SUM(D2:D5)');
  registry.getRange('E7').setFormula('=SUM(E2:E5)');
  registry.getRange('F7').setFormula('=SUM(F2:F5)');
  registry.getRange('G7').setFormula('=SUM(G2:G5)');
  registry.getRange('A7').setFontWeight('bold');
  registry.getRange('A9').setFormula('=IF(D7<>Settings!$B$2,"⚠ Commitment ≠ Budget","")');
  registry.getRange('A9').setFontColor('#CC0000');
  registry.getRange('D2:D7').setNumberFormat(INR);
  registry.getRange('E2:E7').setNumberFormat(PCT);
  registry.getRange('F2:G7').setNumberFormat(INR);

  // ---------- Payment Schedule ----------
  schedule.getRange('A1:L1').setValues([['Payment ID', 'Partner Name', 'Instalment Number',
    'Payment Due Date', 'Amount Due', 'Actual Payment Date', 'Amount Paid',
    'Balance to Pay', 'Payment Status', 'Days Late', 'Payment Reference', 'Notes']]);
  schedule.getRange('A1:L1').setFontWeight('bold');
  const dv = SpreadsheetApp.newDataValidation()
    .requireValueInRange(registry.getRange('B2:B5'), false).build();
  schedule.getRange('B2:B1000').setDataValidation(dv);
  const hF = [], iF = [], jF = [];
  for (let r = 2; r <= 1000; r++) {
    hF.push([`=IF(E${r}="","",MAX(0,E${r}-G${r}))`]);
    iF.push([`=IF(E${r}="","",IF(G${r}>=E${r},"Paid",IF(G${r}>0,IF(D${r}<TODAY(),"Partially Paid - Overdue","Partially Paid"),IF(D${r}<TODAY(),"Overdue","Pending"))))`]);
    jF.push([`=IF(OR(E${r}="",D${r}=""),0,IF(F${r}<>"",MAX(0,F${r}-D${r}),IF(H${r}>0,MAX(0,TODAY()-D${r}),0)))`]);
  }
  schedule.getRange('H2:H1000').setFormulas(hF);
  schedule.getRange('I2:I1000').setFormulas(iF);
  schedule.getRange('J2:J1000').setFormulas(jF);
  schedule.getRange('E2:E1000').setNumberFormat(INR);
  schedule.getRange('G2:G1000').setNumberFormat(INR);
  schedule.getRange('H2:H1000').setNumberFormat(INR);
  schedule.getRange('D2:D1000').setNumberFormat(DATE);
  schedule.getRange('F2:F1000').setNumberFormat(DATE);
  addScheduleCF(schedule);

  // ---------- Budget Breakdown ----------
  budget.getRange('A1:F1').setValues([['Category', 'Estimated Cost', 'Actual Cost',
    'Variance', 'Percentage of Total Budget', 'Notes']]);
  budget.getRange('A1:F1').setFontWeight('bold');
  for (let r = 2; r <= 11; r++) {
    budget.getRange(r, 4).setFormula(`=C${r}-B${r}`);
    budget.getRange(r, 5).setFormula(`=IFERROR(B${r}/Settings!$B$2,0)`);
  }
  budget.getRange('A13').setValue('Total');
  budget.getRange('B13').setFormula('=SUM(B2:B11)');
  budget.getRange('C13').setFormula('=SUM(C2:C11)');
  budget.getRange('D13').setFormula('=C13-B13');
  budget.getRange('A13').setFontWeight('bold');
  budget.getRange('A15').setFormula('=IF(B13>Settings!$B$2,"⚠ Estimated exceeds budget","")');
  budget.getRange('A15').setFontColor('#CC0000');
  budget.getRange('B2:C13').setNumberFormat(INR);
  budget.getRange('E2:E11').setNumberFormat(PCT);

  // ---------- Expense Tracker ----------
  expense.getRange('A1:J1').setValues([['Expense ID', 'Expense Date', 'Category', 'Vendor',
    'Description', 'Amount', 'Payment Status', 'Payment Date', 'Receipt or Invoice Link', 'Notes']]);
  expense.getRange('A1:J1').setFontWeight('bold');
  expense.getRange('F2:F200').setNumberFormat(INR);
  expense.getRange('B2:B200').setNumberFormat(DATE);
  expense.getRange('H2:H200').setNumberFormat(DATE);
  // In-sheet totals live OUTSIDE F2:F1000 so the Dashboard SUM doesn't double-count
  expense.getRange('A1002').setValue('Total Expenses');
  expense.getRange('F1002').setFormula('=SUM(F2:F1000)');
  expense.getRange('F1002').setNumberFormat(INR);
  expense.getRange('A1002').setFontWeight('bold');
  expense.getRange('A1004').setValue('Category');
  expense.getRange('B1004').setValue('Total');
  expense.getRange('A1004:B1004').setFontWeight('bold');
  // Example category summary rows — extend A1005+ with category names; B sums that category
  for (let r = 1005; r <= 1010; r++) {
    expense.getRange(r, 2).setFormula(`=IF(A${r}="","",SUMIF(C2:C1000,A${r},F2:F1000))`);
    expense.getRange(r, 2).setNumberFormat(INR);
  }

  // ---------- Dashboard ----------
  dashboard.getRange('A1').setValue('Finance & Investment Dashboard');
  dashboard.getRange('A1').setFontWeight('bold').setFontSize(14);
  dashboard.getRange('A3:A13').setValues([
    ['Total Project Budget'], ['Total Partner Commitment'], ['Total Amount Collected'],
    ['Total Amount Outstanding'], ['Total Project Expenses'], ['Remaining Approved Budget'],
    ['Available Cash'], ['Funding Progress'], ['Project Status'], ['Funding Progress Bar'],
    ['Data Validation Warning']
  ]);
  dashboard.getRange('B3').setFormula('=Settings!$B$2');
  dashboard.getRange('B4').setFormula("=SUM('Partner Registry'!D2:D5)");
  dashboard.getRange('B5').setFormula("=SUM('Payment Schedule'!G2:G1000)");
  dashboard.getRange('B6').setFormula("=SUM('Payment Schedule'!H2:H1000)");
  dashboard.getRange('B7').setFormula("=SUM('Expense Tracker'!F2:F1000)");
  dashboard.getRange('B8').setFormula('=MAX(0,B3-B7)');
  dashboard.getRange('B9').setFormula('=B5-B7');
  dashboard.getRange('B10').setFormula('=IFERROR(B5/B3,0)');
  dashboard.getRange('B11').setFormula('=IF(B5>=B3,"Fully Funded",IF(B5>0,"Partially Funded","Not Funded"))');
  dashboard.getRange('B12').setFormula('=SPARKLINE(B10,{"charttype","bar";"max",1;"color1","#34A853"})');
  dashboard.getRange('B13').setFormula('=IF(OR(B6<0,B9<0,B7>B3,B4<>Settings!$B$2),"CHECK","OK")');
  dashboard.getRange('B3:B9').setNumberFormat(INR);
  dashboard.getRange('B10').setNumberFormat(PCT);
  dashboard.getRange('A3:A13').setFontWeight('bold');
  addDashboardCF(dashboard);

  // Partner summary (header row 16, data 17-20)
  dashboard.getRange('A16:F16').setValues([['Partner Name', 'Commitment', 'Amount Paid',
    'Outstanding', 'Ownership %', 'Partner Status']]);
  dashboard.getRange('A16:F16').setFontWeight('bold');
  dashboard.getRange('A17:A20').setFormulas([["='Partner Registry'!B2"], ["='Partner Registry'!B3"],
    ["='Partner Registry'!B4"], ["='Partner Registry'!B5"]]);
  dashboard.getRange('B17:B20').setFormulas([["='Partner Registry'!D2"], ["='Partner Registry'!D3"],
    ["='Partner Registry'!D4"], ["='Partner Registry'!D5"]]);
  dashboard.getRange('C17:C20').setFormulas([["='Partner Registry'!F2"], ["='Partner Registry'!F3"],
    ["='Partner Registry'!F4"], ["='Partner Registry'!F5"]]);
  dashboard.getRange('D17:D20').setFormulas([["='Partner Registry'!G2"], ["='Partner Registry'!G3"],
    ["='Partner Registry'!G4"], ["='Partner Registry'!G5"]]);
  dashboard.getRange('E17:E20').setFormulas([["='Partner Registry'!E2"], ["='Partner Registry'!E3"],
    ["='Partner Registry'!E4"], ["='Partner Registry'!E5"]]);
  dashboard.getRange('F17:F20').setFormulas([["='Partner Registry'!H2"], ["='Partner Registry'!H3"],
    ["='Partner Registry'!H4"], ["='Partner Registry'!H5"]]);
  dashboard.getRange('B17:B20').setNumberFormat(INR);
  dashboard.getRange('C17:D20').setNumberFormat(INR);
  dashboard.getRange('E17:E20').setNumberFormat(PCT);

  // ---------- Formatting / controls ----------
  [settings, registry, schedule, budget, expense].forEach(s => s.setFrozenRows(1));
  registry.getRange('A1:I5').createFilter();
  schedule.getRange('A1:L1000').createFilter();
  budget.getRange('A1:F11').createFilter();
  expense.getRange('A1:J200').createFilter();
  // visual distinction: formula columns light grey, input columns white
  grey(registry.getRange('E2:H5'));
  grey(schedule.getRange('H2:J1000'));
  grey(budget.getRange('D2:E11'));
  grey(dashboard.getRange('B3:B13'));
  // light protection (warning only — owner can still edit)
  warnProtect(registry.getRange('E2:H5'), 'Registry formula');
  warnProtect(schedule.getRange('H2:J1000'), 'Schedule formula');
  warnProtect(dashboard.getRange('B3:B13'), 'Dashboard formula');

  // Sheet order to match spec: Dashboard, Settings, Budget, Registry, Schedule, Expense
  orderSheets(ss, ['Dashboard', 'Settings', 'Budget Breakdown', 'Partner Registry', 'Payment Schedule', 'Expense Tracker']);

  Logger.log('Workbook built: ' + ss.getUrl());
  return ss.getUrl();
}

function addScheduleCF(sheet) {
  const rng = sheet.getRange('I2:I1000');
  const red = '#EA9999', yellow = '#FFE599', green = '#B6D7A8';
  const rules = sheet.getConditionalFormatRules();
  [['Overdue', red], ['Partially Paid - Overdue', red],
   ['Pending', yellow], ['Partially Paid', yellow], ['Paid', green]].forEach(([txt, color]) => {
    rules.push(SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo(txt).setBackground(color).setRanges([rng]).build());
  });
  sheet.setConditionalFormatRules(rules);
}

function addDashboardCF(sheet) {
  const rng = sheet.getRange('B13');
  const rules = sheet.getConditionalFormatRules();
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo('CHECK').setBackground('#EA9999').setRanges([rng]).build());
  rules.push(SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo('OK').setBackground('#B6D7A8').setRanges([rng]).build());
  sheet.setConditionalFormatRules(rules);
}

function grey(range) { range.setBackground('#F3F3F3'); }

function warnProtect(range, desc) {
  const p = range.protect();
  p.setDescription(desc);
  p.setWarningOnly(true);
}

function orderSheets(ss, names) {
  names.forEach((name, i) => {
    ss.getSheetByName(name).activate();
    ss.moveActiveSheet(i + 1);
  });
}
