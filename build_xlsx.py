"""Build the Finance & Investment Dashboard .xlsx (openpyxl).
Mirrors the agreed spec. Import into Google Sheets (set locale India) for ₹ + lakh grouping + SPARKLINE.
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import CellIsRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

INR = u'\u20b9#,##0'
PCT = '0.0000%'
DATEF = 'yyyy-mm-dd'
RED = PatternFill(fill_type='solid', fgColor='EA9999')
YEL = PatternFill(fill_type='solid', fgColor='FFE599')
GRN = PatternFill(fill_type='solid', fgColor='B6D7A8')
GREY = PatternFill(fill_type='solid', fgColor='F3F3F3')
BOLD = Font(bold=True)

wb = Workbook()

def hdr(ws, headers, row=1):
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=c, value=h)
        cell.font = BOLD
        cell.fill = PatternFill(fill_type='solid', fgColor='EFEFEF')

# ---------- Settings ----------
settings = wb.active
settings.title = 'Settings'
hdr(settings, ['Setting', 'Value'])
settings.append(['Total Project Budget', 7000000])
settings.append(['Currency', 'INR'])
settings.append(['Project Start Date', ''])
settings.append(['Project End Date', ''])
settings['B2'].number_format = INR
settings.freeze_panes = 'A2'

# ---------- Partner Registry ----------
reg = wb.create_sheet('Partner Registry')
hdr(reg, ['Partner ID', 'Partner Name', 'Contact Email', 'Contribution Commitment',
          'Ownership Percentage', 'Total Amount Paid', 'Outstanding Amount', 'Partner Status', 'Notes'])
partners = [('P001', 'Partner A', 2000000), ('P002', 'Partner B', 2000000),
            ('P003', 'Partner C', 2000000), ('P004', 'Partner D', 1000000)]
for i, (pid, name, amt) in enumerate(partners, start=2):
    reg.cell(row=i, column=1, value=pid)
    reg.cell(row=i, column=2, value=name)
    reg.cell(row=i, column=4, value=amt)
for r in range(2, 6):
    reg.cell(row=r, column=5, value=f'=IFERROR(D{r}/Settings!$B$2,0)')
    reg.cell(row=r, column=6, value=f"=SUMIF('Payment Schedule'!$B$2:$B$1000,B{r},'Payment Schedule'!$G$2:$G$1000)")
    reg.cell(row=r, column=7, value=f'=MAX(0,D{r}-F{r})')
    reg.cell(row=r, column=8, value=f'=IF(D{r}="","",IF(F{r}>=D{r},"Fully Paid",IF(F{r}>0,"Partially Paid","Not Paid")))')
reg.cell(row=7, column=1, value='Total').font = BOLD
reg.cell(row=7, column=4, value='=SUM(D2:D5)')
reg.cell(row=7, column=5, value='=SUM(E2:E5)')
reg.cell(row=7, column=6, value='=SUM(F2:F5)')
reg.cell(row=7, column=7, value='=SUM(G2:G5)')
reg.cell(row=9, column=1, value='=IF(D7<>Settings!$B$2,"Commitment != Budget","")')
reg.cell(row=9, column=1).font = Font(color='CC0000')
for r in range(2, 8):
    reg.cell(row=r, column=4).number_format = INR
    reg.cell(row=r, column=5).number_format = PCT
    reg.cell(row=r, column=6).number_format = INR
    reg.cell(row=r, column=7).number_format = INR
for r in range(2, 6):
    for col in (5, 6, 7, 8):
        reg.cell(row=r, column=col).fill = GREY
reg.freeze_panes = 'A2'
reg.auto_filter.ref = 'A1:I5'

# ---------- Payment Schedule ----------
sch = wb.create_sheet('Payment Schedule')
sch_headers = ['Payment ID', 'Partner Name', 'Instalment Number', 'Payment Due Date', 'Amount Due',
               'Actual Payment Date', 'Amount Paid', 'Balance to Pay', 'Payment Status', 'Days Late',
               'Payment Reference', 'Notes']
hdr(sch, sch_headers)
dv = DataValidation(type='list', formula1="='Partner Registry'!$B$2:$B$5", allow_blank=True)
sch.add_data_validation(dv)
dv.add('B2:B1000')
for r in range(2, 1001):
    sch.cell(row=r, column=8, value=f'=IF(E{r}="","",MAX(0,E{r}-G{r}))')
    sch.cell(row=r, column=9, value=f'=IF(E{r}="","",IF(G{r}>=E{r},"Paid",IF(G{r}>0,IF(D{r}<TODAY(),"Partially Paid - Overdue","Partially Paid"),IF(D{r}<TODAY(),"Overdue","Pending"))))')
    sch.cell(row=r, column=10, value=f'=IF(OR(E{r}="",D{r}=""),0,IF(F{r}<>"",MAX(0,F{r}-D{r}),IF(H{r}>0,MAX(0,TODAY()-D{r}),0)))')
    if r <= 1000:
        sch.cell(row=r, column=5).number_format = INR
        sch.cell(row=r, column=7).number_format = INR
        sch.cell(row=r, column=8).number_format = INR
        sch.cell(row=r, column=4).number_format = DATEF
        sch.cell(row=r, column=6).number_format = DATEF
sch.conditional_formatting.add('I2:I1000', CellIsRule(operator='equal', formula=['"Overdue"'], fill=RED))
sch.conditional_formatting.add('I2:I1000', CellIsRule(operator='equal', formula=['"Partially Paid - Overdue"'], fill=RED))
sch.conditional_formatting.add('I2:I1000', CellIsRule(operator='equal', formula=['"Pending"'], fill=YEL))
sch.conditional_formatting.add('I2:I1000', CellIsRule(operator='equal', formula=['"Partially Paid"'], fill=YEL))
sch.conditional_formatting.add('I2:I1000', CellIsRule(operator='equal', formula=['"Paid"'], fill=GRN))
for r in range(2, 1001):
    for col in (8, 9, 10):
        sch.cell(row=r, column=col).fill = GREY
sch.freeze_panes = 'A2'
sch.auto_filter.ref = 'A1:L1000'

# ---------- Budget Breakdown ----------
bud = wb.create_sheet('Budget Breakdown')
hdr(bud, ['Category', 'Estimated Cost', 'Actual Cost', 'Variance', 'Percentage of Total Budget', 'Notes'])
for r in range(2, 12):
    bud.cell(row=r, column=4, value=f'=C{r}-B{r}')
    bud.cell(row=r, column=5, value=f'=IFERROR(B{r}/Settings!$B$2,0)')
bud.cell(row=13, column=1, value='Total').font = BOLD
bud.cell(row=13, column=2, value='=SUM(B2:B11)')
bud.cell(row=13, column=3, value='=SUM(C2:C11)')
bud.cell(row=13, column=4, value='=C13-B13')
bud.cell(row=15, column=1, value='=IF(B13>Settings!$B$2,"Estimated exceeds budget","")')
bud.cell(row=15, column=1).font = Font(color='CC0000')
for r in range(2, 14):
    bud.cell(row=r, column=2).number_format = INR
    bud.cell(row=r, column=3).number_format = INR
for r in range(2, 12):
    bud.cell(row=r, column=5).number_format = PCT
    bud.cell(row=r, column=4).fill = GREY
    bud.cell(row=r, column=5).fill = GREY
bud.freeze_panes = 'A2'
bud.auto_filter.ref = 'A1:F11'

# ---------- Expense Tracker ----------
exp = wb.create_sheet('Expense Tracker')
hdr(exp, ['Expense ID', 'Expense Date', 'Category', 'Vendor', 'Description', 'Amount',
          'Payment Status', 'Payment Date', 'Receipt or Invoice Link', 'Notes'])
exp.cell(row=1002, column=1, value='Total Expenses').font = BOLD
exp.cell(row=1002, column=6, value='=SUM(F2:F1000)')
exp.cell(row=1002, column=6).number_format = INR
exp.cell(row=1004, column=1, value='Category').font = BOLD
exp.cell(row=1004, column=2, value='Total').font = BOLD
for r in range(1005, 1011):
    exp.cell(row=r, column=2, value=f'=IF(A{r}="","",SUMIF(C2:C1000,A{r},F2:F1000))')
    exp.cell(row=r, column=2).number_format = INR
for r in range(2, 201):
    exp.cell(row=r, column=6).number_format = INR
    exp.cell(row=r, column=2).number_format = DATEF
    exp.cell(row=r, column=8).number_format = DATEF
exp.freeze_panes = 'A2'
exp.auto_filter.ref = 'A1:J200'

# ---------- Dashboard ----------
dash = wb.create_sheet('Dashboard')
dash['A1'] = 'Finance & Investment Dashboard'
dash['A1'].font = Font(bold=True, size=14)
metrics = [
    ('Total Project Budget', '=Settings!$B$2'),
    ('Total Partner Commitment', "=SUM('Partner Registry'!D2:D5)"),
    ('Total Amount Collected', "=SUM('Payment Schedule'!G2:G1000)"),
    ('Total Amount Outstanding', "=SUM('Payment Schedule'!H2:H1000)"),
    ('Total Project Expenses', "=SUM('Expense Tracker'!F2:F1000)"),
    ('Remaining Approved Budget', '=MAX(0,B3-B7)'),
    ('Available Cash', '=B5-B7'),
    ('Funding Progress', '=IFERROR(B5/B3,0)'),
    ('Project Status', '=IF(B5>=B3,"Fully Funded",IF(B5>0,"Partially Funded","Not Funded"))'),
    ('Funding Progress Bar', '=SPARKLINE(B10,{"charttype","bar";"max",1;"color1","#34A853"})'),
    ('Data Validation Warning', '=IF(OR(B6<0,B9<0,B7>B3,B4<>Settings!$B$2),"CHECK","OK")'),
]
for i, (label, formula) in enumerate(metrics, start=3):
    dash.cell(row=i, column=1, value=label).font = BOLD
    dash.cell(row=i, column=2, value=formula)
for r in range(3, 10):
    dash.cell(row=r, column=2).number_format = INR
dash.cell(row=10, column=2).number_format = PCT
dash.cell(row=13, column=2).fill = GREY
dash.conditional_formatting.add('B13', CellIsRule(operator='equal', formula=['"CHECK"'], fill=RED))
dash.conditional_formatting.add('B13', CellIsRule(operator='equal', formula=['"OK"'], fill=GRN))
# partner summary
ps_headers = ['Partner Name', 'Commitment', 'Amount Paid', 'Outstanding', 'Ownership %', 'Partner Status']
for c, h in enumerate(ps_headers, 1):
    dash.cell(row=16, column=c, value=h).font = BOLD
for r in range(17, 21):
    pr = r - 15  # partner row 2..5
    dash.cell(row=r, column=1, value=f"='Partner Registry'!B{pr}")
    dash.cell(row=r, column=2, value=f"='Partner Registry'!D{pr}")
    dash.cell(row=r, column=3, value=f"='Partner Registry'!F{pr}")
    dash.cell(row=r, column=4, value=f"='Partner Registry'!G{pr}")
    dash.cell(row=r, column=5, value=f"='Partner Registry'!E{pr}")
    dash.cell(row=r, column=6, value=f"='Partner Registry'!H{pr}")
    dash.cell(row=r, column=2).number_format = INR
    dash.cell(row=r, column=3).number_format = INR
    dash.cell(row=r, column=4).number_format = INR
    dash.cell(row=r, column=5).number_format = PCT

# reorder to spec: Dashboard, Settings, Budget Breakdown, Partner Registry, Payment Schedule, Expense Tracker
order = ['Dashboard', 'Settings', 'Budget Breakdown', 'Partner Registry', 'Payment Schedule', 'Expense Tracker']
wb._sheets.sort(key=lambda s: order.index(s.title))
wb.active = 0

out = 'finance_dashboard.xlsx'
wb.save(out)
print('SAVED', out)
