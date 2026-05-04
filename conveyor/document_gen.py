"""
Генерация кредитного договора в формате .docx.
Структура по 353-ФЗ: Общие условия + Индивидуальные условия.
"""
from decimal import Decimal
from io import BytesIO
from datetime import date

from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from .pdn import build_payment_schedule


def _add_heading(doc, text, level=1):
    """Добавить заголовок с форматированием."""
    heading = doc.add_heading(text, level=level)
    for run in heading.runs:
        run.font.color.rgb = RGBColor(0x1B, 0x2A, 0x4A)
    return heading


def _add_paragraph(doc, text, bold=False, alignment=None):
    """Добавить абзац с опциональным форматированием."""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(11)
    run.font.name = 'Times New Roman'
    run.bold = bold
    if alignment:
        p.alignment = alignment
    return p


def generate_contract(application) -> BytesIO:
    """
    Генерация .docx кредитного договора.
    Возвращает BytesIO с содержимым файла.
    """
    doc = Document()

    # Настройка стилей
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.font.size = Pt(11)

    # Настройка полей страницы
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(3)
        section.right_margin = Cm(1.5)

    # ========================
    # ЗАГОЛОВОК ДОГОВОРА
    # ========================
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run('КРЕДИТНЫЙ ДОГОВОР')
    run.bold = True
    run.font.size = Pt(16)
    run.font.name = 'Times New Roman'

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run(
        f'№ КД-{application.pk:06d} от {date.today().strftime("%d.%m.%Y")} г.'
    )
    run.font.size = Pt(12)
    run.font.name = 'Times New Roman'

    doc.add_paragraph()

    # ========================
    # ЧАСТЬ I: ОБЩИЕ УСЛОВИЯ
    # ========================
    _add_heading(doc, 'ЧАСТЬ I. ОБЩИЕ УСЛОВИЯ ДОГОВОРА', level=1)

    _add_paragraph(doc,
        '1. Кредитор предоставляет Заёмщику денежные средства (кредит) '
        'в размере и на условиях, предусмотренных настоящим Договором, '
        'а Заёмщик обязуется возвратить полученный кредит и уплатить '
        'проценты за пользование кредитом.'
    )

    _add_paragraph(doc,
        '2. Погашение кредита осуществляется аннуитетными (равными) '
        'ежемесячными платежами в соответствии с графиком платежей, '
        'являющимся неотъемлемой частью настоящего Договора.'
    )

    _add_paragraph(doc,
        '3. Заёмщик вправе досрочно погасить кредит полностью или '
        'частично, уведомив Кредитора не менее чем за 30 дней до '
        'предполагаемой даты досрочного возврата.'
    )

    _add_paragraph(doc,
        '4. В случае нарушения срока возврата кредита и (или) уплаты '
        'процентов Заёмщик уплачивает Кредитору неустойку в размере '
        '20% годовых от суммы просроченной задолженности за каждый '
        'день просрочки (в соответствии со ст. 5 353-ФЗ).'
    )

    _add_paragraph(doc,
        '5. Кредитор имеет право уступить права требования по '
        'настоящему Договору третьим лицам, в том числе '
        'не являющимся кредитными организациями.'
    )

    _add_paragraph(doc,
        '6. Споры между сторонами разрешаются путём переговоров, '
        'а при недостижении согласия — в судебном порядке по месту '
        'нахождения Кредитора.'
    )

    doc.add_page_break()

    # ========================
    # ЧАСТЬ II: ИНДИВИДУАЛЬНЫЕ УСЛОВИЯ
    # ========================
    _add_heading(doc, 'ЧАСТЬ II. ИНДИВИДУАЛЬНЫЕ УСЛОВИЯ ДОГОВОРА', level=1)

    _add_paragraph(doc,
        'Индивидуальные условия договора потребительского кредита '
        '(согласно ст. 5 Федерального закона от 21.12.2013 № 353-ФЗ '
        '«О потребительском кредите (займе)»):',
        bold=True
    )

    # Таблица индивидуальных условий
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Заголовки
    hdr = table.rows[0].cells
    hdr[0].text = '№ п/п и наименование условия'
    hdr[1].text = 'Значение'
    for cell in hdr:
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(10)

    # Данные индивидуальных условий
    conditions = [
        ('1. Заёмщик',
         f'{application.full_name}'),
        ('2. Паспортные данные',
         f'Серия {application.passport_series} '
         f'Номер {application.passport_number}\n'
         f'Выдан: {application.passport_issued_by}\n'
         f'Дата выдачи: {application.passport_date.strftime("%d.%m.%Y")}'),
        ('3. СНИЛС', application.snils),
        ('4. ИНН', application.inn),
        ('5. Дата рождения',
         application.birth_date.strftime('%d.%m.%Y')),
        ('6. Сумма кредита',
         f'{application.credit_amount:,.2f} руб.'),
        ('7. Срок кредита',
         f'{application.credit_term_months} мес.'),
        ('8. Процентная ставка',
         f'{application.interest_rate}% годовых'),
        ('9. Ежемесячный аннуитетный платёж',
         f'{application.monthly_payment:,.2f} руб.'),
        ('10. Показатель долговой нагрузки (ПДН)',
         f'{application.pdn_value}%'),
        ('11. Количество членов семьи',
         str(application.family_members)),
        ('12. Расходы на содержание семьи',
         f'{application.family_expenses:,.2f} руб./мес.'),
    ]

    if application.has_spouse:
        conditions.append(
            ('13. Доход супруга/супруги',
             f'{application.spouse_income:,.2f} руб./мес.')
        )

    for name, value in conditions:
        row = table.add_row().cells
        row[0].text = name
        row[1].text = str(value)
        for cell in row:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)

    # Ширина столбцов
    for row in table.rows:
        row.cells[0].width = Inches(3)
        row.cells[1].width = Inches(3.5)

    doc.add_paragraph()

    # ========================
    # ГРАФИК ПЛАТЕЖЕЙ
    # ========================
    _add_heading(doc, 'Приложение: График аннуитетных платежей', level=2)

    schedule = build_payment_schedule(
        application.credit_amount,
        application.interest_rate,
        application.credit_term_months
    )

    # Таблица графика
    sched_table = doc.add_table(rows=1, cols=5)
    sched_table.style = 'Table Grid'
    sched_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    headers = ['Месяц', 'Платёж (руб.)', 'Проценты (руб.)',
               'Осн. долг (руб.)', 'Остаток (руб.)']
    hdr_cells = sched_table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for p in hdr_cells[i].paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(9)

    for item in schedule:
        row_cells = sched_table.add_row().cells
        row_cells[0].text = str(item['month'])
        row_cells[1].text = f"{item['payment']:,.2f}"
        row_cells[2].text = f"{item['interest']:,.2f}"
        row_cells[3].text = f"{item['principal']:,.2f}"
        row_cells[4].text = f"{item['balance']:,.2f}"
        for cell in row_cells:
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                for run in p.runs:
                    run.font.size = Pt(9)
        # Номер месяца — по центру
        for p in row_cells[0].paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph()
    doc.add_paragraph()

    # ========================
    # ПОДПИСИ СТОРОН
    # ========================
    _add_heading(doc, 'Подписи сторон', level=2)

    sign_table = doc.add_table(rows=3, cols=2)
    sign_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    sign_table.rows[0].cells[0].text = 'КРЕДИТОР:'
    sign_table.rows[0].cells[1].text = 'ЗАЁМЩИК:'

    sign_table.rows[1].cells[0].text = '\n\n_________________ / И.О. Фамилия /'
    sign_table.rows[1].cells[1].text = (
        f'\n\n_________________ / {application.full_name} /'
    )

    sign_table.rows[2].cells[0].text = f'Дата: {date.today().strftime("%d.%m.%Y")}'
    sign_table.rows[2].cells[1].text = f'Дата: {date.today().strftime("%d.%m.%Y")}'

    for row in sign_table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(11)
                    run.font.name = 'Times New Roman'

    # Сохранение в BytesIO
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
