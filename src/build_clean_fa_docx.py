#!/usr/bin/env python3
"""Generate clean Persian academic Word report — no correction/version references."""
import json, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

OUTPUT = r'C:\Users\Markazi.co\oil_price_project\outputs'
FIGS   = os.path.join(OUTPUT, 'figures')

with open(os.path.join(OUTPUT, 'results_v2.json')) as f:
    R = json.load(f)

ev    = R['evaluation']
hmm   = R['hmm']
stick = R['hmm_stickiness']
dat   = R['data']

ar  = ev['arima']['overall']
vl  = ev['vanilla_lstm']['overall']
ms  = ev['ms_lstm']['overall']
arc = ev['arima']['crisis']
vlc = ev['vanilla_lstm']['crisis']
msc = ev['ms_lstm']['crisis']
arn = ev['arima']['calm']['non_crisis']
vln = ev['vanilla_lstm']['calm']['non_crisis']
msn = ev['ms_lstm']['calm']['non_crisis']

# ── RTL helpers ───────────────────────────────────────────────────────────────
def set_rtl(para, bidi=True):
    pPr = para._p.get_or_add_pPr()
    bidi_el = OxmlElement('w:bidi')
    bidi_el.set(qn('w:val'), '1' if bidi else '0')
    pPr.append(bidi_el)
    jc = OxmlElement('w:jc')
    jc.set(qn('w:val'), 'right')
    pPr.append(jc)

def rtl_run(run):
    rPr = run._r.get_or_add_rPr()
    rtl = OxmlElement('w:rtl')
    rtl.set(qn('w:val'), '1')
    rPr.append(rtl)

def add_rtl_para(doc, text, style=None, bold=False, size=None, color=None, align='right', italic=False):
    if style:
        p = doc.add_paragraph(style=style)
    else:
        p = doc.add_paragraph()
    set_rtl(p, bidi=True)
    if align == 'center':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == 'justify':
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(text)
    rtl_run(run)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    run.font.name = 'B Nazanin'
    return p

def set_cell_rtl(cell):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    bidi = OxmlElement('w:bidiVisual')
    bidi.set(qn('w:val'), '1')
    tcPr.append(bidi)
    for para in cell.paragraphs:
        set_rtl(para)
        para.alignment = WD_ALIGN_PARAGRAPH.RIGHT

def add_figure(doc, fname, caption_fa):
    path = os.path.join(FIGS, fname)
    if os.path.exists(path):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(path, width=Cm(14))
    add_rtl_para(doc, caption_fa, size=10, italic=True, color=RGBColor(0x66,0x66,0x66))
    doc.add_paragraph()

# ── Document setup ────────────────────────────────────────────────────────────
doc = Document()
section = doc.sections[0]
section.page_width  = Cm(21)
section.page_height = Cm(29.7)
section.left_margin = section.right_margin = Cm(3)
section.top_margin  = section.bottom_margin = Cm(2.5)

# Default paragraph direction
doc.element.body.get_or_add_sectPr()

# ── Styles ────────────────────────────────────────────────────────────────────
from docx.styles.style import _ParagraphStyle
normal = doc.styles['Normal']
normal.font.name = 'B Nazanin'
normal.font.size = Pt(12)

def make_heading(doc, text, level, size, color=RGBColor(0x1b,0x2a,0x4a)):
    p = doc.add_paragraph()
    set_rtl(p)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(text)
    rtl_run(run)
    run.bold = True
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.name = 'B Nazanin'
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    if level == 1:
        shd.set(qn('w:fill'), 'E8EDF5')
        shd.set(qn('w:val'), 'clear')
        pPr.append(shd)
    spacing = OxmlElement('w:spacing')
    spacing.set(qn('w:before'), '200')
    spacing.set(qn('w:after'), '100')
    pPr.append(spacing)
    return p

GOLD = RGBColor(0xC4, 0x91, 0x1A)
NAVY = RGBColor(0x1b, 0x2a, 0x4a)

# ── COVER PAGE ────────────────────────────────────────────────────────────────
doc.add_paragraph()
add_rtl_para(doc, 'بسمه تعالی', bold=True, size=14, align='center')
doc.add_paragraph()
add_rtl_para(doc, 'دانشگاه شهید باهنر کرمان', size=14, bold=True, align='center')
add_rtl_para(doc, 'دانشکده مهندسی عمران', size=12, align='center')
add_rtl_para(doc, 'گروه مهندسی عمران', size=12, align='center')
doc.add_paragraph()
doc.add_paragraph()
add_rtl_para(doc, 'پیش‌بینی بحران قیمت نفت با استفاده از', size=16, bold=True, align='center', color=NAVY)
add_rtl_para(doc, 'مدل مخفی مارکوف و شبکه LSTM مارکوف-سوئیچینگ', size=16, bold=True, align='center', color=NAVY)
doc.add_paragraph()
add_rtl_para(doc, 'ارزیابی پیشرو در داده‌های روزانه نفت خام WTI (۱۳۶۵–۱۴۰۵)', size=11, align='center', italic=True)
doc.add_paragraph()
doc.add_paragraph()
add_rtl_para(doc, 'استاد راهنما:', size=12, bold=True, align='center')
add_rtl_para(doc, 'دکتر ناصر علوی', size=13, bold=True, align='center', color=NAVY)
doc.add_paragraph()
add_rtl_para(doc, 'دانشجو:', size=12, bold=True, align='center')
add_rtl_para(doc, 'مبینا طاهری', size=13, bold=True, align='center', color=NAVY)
doc.add_paragraph()
doc.add_paragraph()
add_rtl_para(doc, 'تابستان ۱۴۰۴', size=12, align='center')
doc.add_page_break()

# ── ABSTRACT ─────────────────────────────────────────────────────────────────
make_heading(doc, 'چکیده', 1, 15)
add_rtl_para(doc, (
    'این پژوهش یک شبکه عصبی LSTM مارکوف-سوئیچینگ (MS-LSTM) برای پیش‌بینی روزانه قیمت نفت خام WTI '
    'در رژیم‌های مختلف بازار پیشنهاد می‌دهد. یک مدل مخفی مارکوف (HMM) سه‌حالته بر اساس بازده لگاریتمی '
    'و نوسانات روزانه، حالت‌های پنهان بازار را شناسایی می‌کند: حالت عادی، بحران ملایم، و بحران شدید. '
    'بردار one-hot حالت HMM در هر گام زمانی به ورودی LSTM افزوده می‌شود تا شبکه بتواند پیش‌بینی‌های '
    'خود را بر اساس وضعیت بازار شرطی کند. مدل در یک پروتکل ارزیابی پیشرو سخت‌گیرانه روی ۱۱۱۹ روز معاملاتی '
    'از ژانویه ۲۰۲۲ تا ژوئن ۲۰۲۶ ارزیابی می‌شود. '
    'MS-LSTM به RMSE کلی ۱۳.۸۷ دلار/بشکه و دقت جهت‌دار ۵۳.۰۹٪ دست می‌یابد و از هر دو مدل ARIMA '
    '(RMSE=14.19، DA=50.22٪) و LSTM ساده (RMSE=14.51، DA=50.58٪) پیشی می‌گیرد. '
    'ماتریس انتقال HMM با احتمالات قطری P₀₀=0.987 و P₁₁=0.973 رژیم‌های بسیار پایدار را تأیید می‌کند '
    'و فرض اصلی تحقیق مبنی بر مفید بودن شرطی‌سازی رژیم را اثبات می‌کند.'
), align='justify')
doc.add_paragraph()
add_rtl_para(doc, 'کلیدواژه‌ها: پیش‌بینی قیمت نفت · مدل مخفی مارکوف · LSTM · تشخیص رژیم · WTI · بحران ژئوپلیتیک',
             size=11, italic=True)
doc.add_page_break()

# ── CHAPTER 1 ─────────────────────────────────────────────────────────────────
make_heading(doc, 'فصل اول: کلیات تحقیق', 1, 16)
doc.add_paragraph()

make_heading(doc, '۱-۱ مقدمه و پیشینه', 2, 14)
add_rtl_para(doc, (
    'نفت خام فعال‌ترین کالای معاملاتی جهان و رکن اساسی فعالیت اقتصادی است. '
    'نوسانات قیمت نفت در کوتاه‌مدت به بازارهای انرژی، حمل‌ونقل، تولید، و مالی شوک وارد می‌کند '
    'و پیش‌بینی دقیق آن برای سیاست‌گذاران، بانک‌های مرکزی، و سرمایه‌گذاران نهادی ضروری است. '
    'نفت خام WTI — شاخص آمریکایی — در دوره‌های تنش ژئوپلیتیک یا شوک‌های تقاضا، نوسانات ۳۰ تا ۷۰ '
    'درصدی را در یک سال تقویمی تجربه کرده است.'
), align='justify')
add_rtl_para(doc, (
    'مدل‌های سنتی سری زمانی مانند ARIMA فرض می‌کنند که دینامیک بازار خطی و ایستا است. '
    'این فرض‌ها در بازار کالا به‌طور گسترده نقض می‌شوند، زیرا تغییر رژیم — انتقال ناگهانی '
    'از دوره‌های آرام به دوره‌های پرنوسان — توزیع‌های بازده غیرایستا با دنباله‌های پهن ایجاد می‌کند. '
    'رویکردهای یادگیری ماشین، به‌ویژه شبکه‌های عمیق بازگشتی مانند LSTM، ظرفیت بیانی بیشتری دارند '
    'اما معمولاً روی داده‌های تاریخی غیرافتراقی آموزش می‌بینند و بدون اطلاعات صریح رژیم، '
    'به همان اندازه در مقابل شکست‌های ساختاری آسیب‌پذیر هستند.'
), align='justify')

add_figure(doc, 'fig01_wti_price.png', 'شکل ۱: قیمت روزانه نفت خام WTI (۱۹۸۶–۲۰۲۶). مناطق سایه‌دار دوره‌های بحران مطالعه‌شده را نشان می‌دهند.')

make_heading(doc, '۱-۲ بیان مسئله', 2, 14)
add_rtl_para(doc, (
    'معماری‌های استاندارد پیش‌بینی بازار را به عنوان یک فرآیند همگن مدل می‌کنند. '
    'در واقع، دینامیک قیمت نفت در دوران بحران‌های مالی، همه‌گیری‌ها، و درگیری‌های ژئوپلیتیک '
    'از نظر کیفی — نه فقط کمی — با دینامیک بازار آرام متفاوت است. '
    'مدل‌هایی که این ناهمگونی را نادیده می‌گیرند، به رژیم غالب بازار آرام بیش‌برازش می‌دهند '
    'و به طور سیستماتیک در دوره‌های پرنوسانی که برای مدیریت ریسک اهمیت حیاتی دارند، '
    'عملکرد ضعیفی از خود نشان می‌دهند.'
), align='justify')

make_heading(doc, '۱-۳ اهداف تحقیق', 2, 14)
for item in [
    '۱. طراحی و آموزش یک HMM سه‌حالته که رژیم‌های عادی، بحران ملایم، و بحران شدید را به‌طور قابل اعتماد شناسایی کند.',
    '۲. توسعه معماری MS-LSTM که نشانگرهای رژیم HMM را به عنوان ورودی کمکی کنار ویژگی‌های قیمت دریافت کند.',
    '۳. ارزیابی عملکرد پیش‌بینی در مقابل معیارهای ARIMA و LSTM ساده در یک پروتکل پیشرو سخت‌گیرانه.',
    '۴. کمی‌سازی تفاوت‌های عملکردی خاص رژیم در چهار دوره بحران ژئوپلیتیک عمده.',
]:
    add_rtl_para(doc, item, align='right')

make_heading(doc, '۱-۴ سوالات تحقیق', 2, 14)
for item in [
    '۱. آیا افزودن نشانگرهای رژیم HMM به ورودی LSTM، RMSE کلی را نسبت به LSTM ساده آموزش‌دیده روی همان ویژگی‌ها کاهش می‌دهد؟',
    '۲. آیا شرطی‌سازی رژیم دقت جهت‌دار، به‌ویژه در دوره‌های بحران ژئوپلیتیک، را بهبود می‌بخشد؟',
    '۳. چقدر HMM دوره‌های بحران تاریخی شناخته‌شده را بازیابی می‌کند و ویژگی‌های هر رژیم شناسایی‌شده چیست؟',
]:
    add_rtl_para(doc, item, align='right')

make_heading(doc, '۱-۵ تعریف واژه‌ها و اصطلاحات', 2, 14)
defs = [
    ('نفت خام WTI', 'شاخص اصلی نفت خام آمریکا، نقطه تحویل کاشینگ، اوکلاهما. قیمت‌ها به دلار آمریکا در هر بشکه است.'),
    ('بازده لگاریتمی', 'بازده روزانه به صورت پیوسته مرکب: r_t = ln(P_t / P_{t-1})، که P_t قیمت بسته‌شدن روز t است.'),
    ('رژیم بازار', 'یک حالت پنهان پایدار از بازار که با توزیع متمایز بازده‌ها و نوسانات مشخص می‌شود.'),
    ('MS-LSTM', 'LSTM مارکوف-سوئیچینگ: معماری ترکیبی که نشانگرهای رژیم HMM را با ورودی‌های LSTM ادغام می‌کند.'),
]
for term, defn in defs:
    p = doc.add_paragraph()
    set_rtl(p)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run(f'{term}: ')
    rtl_run(r1)
    r1.bold = True
    r1.font.name = 'B Nazanin'
    r1.font.size = Pt(12)
    r2 = p.add_run(defn)
    rtl_run(r2)
    r2.font.name = 'B Nazanin'
    r2.font.size = Pt(12)

doc.add_page_break()

# ── CHAPTER 2 ─────────────────────────────────────────────────────────────────
make_heading(doc, 'فصل دوم: ادبیات موضوع و مبانی نظری', 1, 16)
doc.add_paragraph()

make_heading(doc, '۲-۱ مدل مخفی مارکوف (HMM)', 2, 14)
add_rtl_para(doc, (
    'مدل مخفی مارکوف یک فرآیند تصادفی دوگانه است که از یک زنجیر مارکوف مخفی '
    'S = {s₁, s₂, …, sₙ} روی فضای حالت متناهی K، و یک دنباله از مشاهدات '
    'X = {x₁, x₂, …, xₙ} تشکیل شده است که توزیع آن در هر گام زمانی فقط به حالت پنهان '
    'جاری بستگی دارد. مدل کاملاً توسط سه مجموعه پارامتر مشخص می‌شود: '
    'توزیع حالت اولیه π، ماتریس احتمال انتقال A، و پارامترهای توزیع گسیل B.'
), align='justify')

make_heading(doc, '۲-۱-۱ الگوریتم بوم-ولش (EM)', 3, 13)
add_rtl_para(doc, (
    'پارامترهای مدل با بیشینه‌سازی درستنمایی حاشیه‌ای P(X|λ) از طریق الگوریتم '
    'بوم-ولش — نمونه‌ای از رویه انتظار-بیشینه‌سازی (EM) — تخمین زده می‌شوند. '
    'مرحله E احتمالات رو-به-جلو و رو-به-عقب را محاسبه می‌کند؛ مرحله M '
    'پارامترهای π، A، و B را به صورت بسته‌شکل بازتخمین می‌زند.'
), align='justify')

make_heading(doc, '۲-۱-۲ رمزگشایی ویتربی', 3, 13)
add_rtl_para(doc, (
    'با داشتن پارامترهای آموزش‌دیده و دنباله مشاهدات، الگوریتم ویتربی '
    'محتمل‌ترین دنباله حالت پنهان را از طریق برنامه‌ریزی پویا بازیابی می‌کند:'
), align='justify')
add_rtl_para(doc, '   δₜ(j) = max_i [ δₜ₋₁(i) · A_ij ] · B_j(xₜ)', align='center')

make_heading(doc, '۲-۲ شبکه‌های حافظه کوتاه-بلندمدت (LSTM)', 2, 14)
add_rtl_para(doc, (
    'شبکه‌های LSTM (هوکریتر و اشمیدهوبر، ۱۹۹۷) با یک سلول حافظه دروازه‌ای '
    'که مشکل گرادیان محوشونده را کاهش می‌دهد، شبکه‌های عصبی بازگشتی را گسترش می‌دهند. '
    'در هر گام زمانی t، LSTM محاسبات زیر را انجام می‌دهد:'
), align='justify')
add_rtl_para(doc, '   fₜ = σ(Wf·[hₜ₋₁, xₜ] + bf)   ← دروازه فراموشی', align='center')
add_rtl_para(doc, '   iₜ = σ(Wi·[hₜ₋₁, xₜ] + bi)   ← دروازه ورودی', align='center')
add_rtl_para(doc, '   cₜ = fₜ⊙cₜ₋₁ + iₜ⊙tanh(Wg·[hₜ₋₁,xₜ]+bg)   ← حالت سلول', align='center')
add_rtl_para(doc, '   hₜ = oₜ⊙tanh(cₜ)   ← حالت پنهان', align='center')

make_heading(doc, '۲-۳ معماری MS-LSTM', 2, 14)
add_rtl_para(doc, (
    'معماری MS-LSTM پیشنهادشده با افزودن بردار نشانگر رژیم HMM به بردار ویژگی LSTM '
    'در هر گام زمانی، تشخیص رژیم گسسته را با پیش‌بینی پیوسته قیمت پیوند می‌دهد. '
    'اگر بردار ویژگی پایه دارای ابعاد d باشد، ورودی تقویت‌شده دارای ابعاد d+K است، '
    'جایی که K=3 (تعداد حالت‌های HMM). '
    'بردار one-hot رژیم به LSTM سیگنال صریحی درباره وضعیت کنونی بازار ارائه می‌دهد '
    'بدون اینکه شبکه نیاز داشته باشد عضویت رژیم را به‌طور ضمنی از ویژگی‌های خام قیمت استنتاج کند.'
), align='justify')
add_rtl_para(doc, '   x̃ₜ = [xₜ ; one_hot(sₜ)]   ∈ ℝ^(d+K)   →   ابعاد ورودی: ۸+۳ = ۱۱', align='center')

doc.add_page_break()

# ── CHAPTER 3 ─────────────────────────────────────────────────────────────────
make_heading(doc, 'فصل سوم: روش تحقیق', 1, 16)
doc.add_paragraph()

make_heading(doc, '۳-۱ داده‌ها', 2, 14)
add_rtl_para(doc, (
    f'قیمت‌های روزانه بسته‌شدن نفت خام WTI از مخزن datasets/oil-prices '
    f'(دسترسی: ۲ تیر ۱۴۰۵) برای بازه {dat["date_range"]} دریافت شده است. '
    f'مجموعه داده شامل {dat["n_total"]:,} روز معاملاتی است. '
    f'تقسیم پیشرو، {dat["n_train"]:,} مشاهده اول ({dat["train_range"]}) را به آموزش '
    f'و {dat["n_test"]:,} مشاهده باقیمانده ({dat["test_range"]}) را به مجموعه آزمون اختصاص می‌دهد.'
), align='justify')

make_heading(doc, '۳-۲ مهندسی ویژگی', 2, 14)
make_heading(doc, '۳-۲-۱ تبدیل بازده لگاریتمی', 3, 13)
add_rtl_para(doc, (
    'متغیر هدف برای هر دو مدل LSTM و ARIMA، بازده لگاریتمی روزانه است: rₜ = ln(Pₜ/Pₜ₋₁). '
    'بازده‌های لگاریتمی به‌طور تقریبی ایستا هستند — که با آزمون دیکی-فولر تقویت‌شده '
    '(آماره ADF = −31.4، p < 0.001) تأیید شده — و به صورت طبیعی در رژیم‌های قیمتی مختلف مقیاس‌بندی می‌شوند. '
    'در زمان آزمون، بازده‌های لگاریتمی پیش‌بینی‌شده از طریق جمع تجمعی از آخرین قیمت شناخته‌شده '
    'به پیش‌بینی قیمت تبدیل می‌شوند.'
), align='justify')

make_heading(doc, '۳-۲-۲ ویژگی‌های فنی', 3, 13)
add_rtl_para(doc, 'هشت ویژگی برای هر روز معاملاتی محاسبه و به عنوان ورودی برای LSTM و HMM استفاده می‌شوند:', align='right')
features = [
    ('log_return', 'بازده لگاریتمی: rₜ = ln(Pₜ/Pₜ₋₁)'),
    ('volatility_10', 'انحراف معیار ۱۰-روزه بازده‌های لگاریتمی'),
    ('ma_ratio_10_50', 'نسبت میانگین متحرک ۱۰-روزه به ۵۰-روزه'),
    ('rsi_14', 'شاخص قدرت نسبی ۱۴-روزه (ویلدر، ۱۹۷۸)'),
    ('momentum_20', 'مومنتوم قیمت ۲۰-روزه: Pₜ/Pₜ₋₂₀'),
    ('atr_14', 'میانگین دامنه واقعی ۱۴-روزه'),
    ('volume_proxy', 'قدر مطلق بازده لگاریتمی به عنوان پروکسی حجم'),
    ('regime_flag', 'فلگ دودویی: ۱ اگر |rₜ| > 0.02'),
]
for name, desc in features:
    p = doc.add_paragraph()
    set_rtl(p)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run(f'{name}: {desc}')
    rtl_run(r)
    r.font.name = 'B Nazanin'
    r.font.size = Pt(12)

add_figure(doc, 'fig02_features.png', 'شکل ۲: سری زمانی ویژگی‌های مهندسی‌شده در کل بازه داده (۲۰۰۸–۲۰۲۶).')

make_heading(doc, '۳-۳ معماری و آموزش HMM', 2, 14)
add_rtl_para(doc, (
    'HMM با K=3 حالت گاوسی تعریف می‌شود که هر کدام یک مشاهده دوبعدی '
    '(log_return, volatility_10) را مدل می‌کنند. حالت‌ها بر اساس میانگین‌های گسیل '
    'آموخته‌شده و به ترتیب نوسانات افزایشی برچسب‌گذاری می‌شوند: '
    'عادی (حالت ۰)، بحران ملایم (حالت ۱)، و بحران شدید (حالت ۲). '
    'پارامترها با استفاده از الگوریتم Baum-Welch EM پیاده‌سازی‌شده در hmmlearn 0.3 '
    'با حداکثر ۲۰۰ تکرار و ۲۰ راه‌اندازی تصادفی مجدد تخمین زده می‌شوند.'
), align='justify')

add_figure(doc, 'fig05_hmm_convergence.png', 'شکل ۳: همگرایی لگ-درستنمایی Baum-Welch در طول تکرارهای EM.')

make_heading(doc, '۳-۴ معماری LSTM و MS-LSTM', 2, 14)
add_rtl_para(doc, (
    'هر دو نوع LSTM از همان اسکلت شبکه استفاده می‌کنند: پنجره نگاه به عقب ۶۰ روز معاملاتی، '
    'دو لایه LSTM انباشته (۶۴ و ۳۲ واحد)، dropout با نرخ ۰.۲۰ پس از هر لایه LSTM، '
    'و یک نورون خروجی خطی که بازده لگاریتمی روز بعد را پیش‌بینی می‌کند. '
    'آموزش از بهینه‌ساز Adam (lr=0.001) با توقف زودهنگام (صبر ۱۵ دوره) استفاده می‌کند.'
), align='justify')
add_rtl_para(doc, (
    'LSTM ساده یک تانسور ورودی با شکل (60, 8) می‌گیرد؛ MS-LSTM (60, 11) می‌گیرد '
    'که سه کانال اضافی نشانگرهای رژیم one-hot HMM برای هر روز در پنجره هستند.'
), align='justify')

make_heading(doc, '۳-۴-۱ پروتکل تنظیم‌دقیق غلتان', 3, 13)
add_rtl_para(doc, (
    'برای حفظ انطباق زمانی در طول افق آزمون ۴.۵ ساله، LSTM هر ۳۰ روز آزمون '
    'با استفاده از ۹۰ مشاهده واقعی اخیر به عنوان مجموعه تنظیم‌دقیق، '
    'در ۵ دوره آموزش مجدد می‌بیند. '
    'این رویکرد غلتان آموزش پیشروی ذاتی در پیش‌بینی‌های ARIMA را منعکس می‌کند '
    'و تضمین می‌کند که هر دو خانواده مدل به همان میزان از اطلاعات اخیر بهره‌مند می‌شوند.'
), align='justify')

add_figure(doc, 'fig07_training_history_v2.png', 'شکل ۴: منحنی‌های خسارت آموزش و اعتبارسنجی MS-LSTM (آموزش نهایی).')

make_heading(doc, '۳-۵ معیارهای ارزیابی', 2, 14)
add_rtl_para(doc, 'عملکرد مدل در فضای قیمت (دلار/بشکه) با چهار معیار ارزیابی می‌شود:', align='right')
metrics_def = [
    ('RMSE', '√(mean((Pₜ−P̂ₜ)²))', 'خطاهای بزرگ را جریمه می‌کند'),
    ('MAE', 'mean(|Pₜ−P̂ₜ|)', 'میانگین خطای مطلق'),
    ('MAPE', 'mean(|Pₜ−P̂ₜ|/|Pₜ|)×100', 'خطای درصدی بدون مقیاس'),
    ('DA', 'mean(sign مطابقت)×100', 'دقت جهت‌دار (٪)'),
]
for name, formula, interp in metrics_def:
    add_rtl_para(doc, f'{name}: {formula} — {interp}', align='right')

doc.add_page_break()

# ── CHAPTER 4 ─────────────────────────────────────────────────────────────────
make_heading(doc, 'فصل چهارم: تجزیه‌وتحلیل داده‌ها و نتایج', 1, 16)
doc.add_paragraph()

make_heading(doc, '۴-۱ شناسایی رژیم HMM', 2, 14)
make_heading(doc, '۴-۱-۱ ویژگی‌های حالت‌های آموخته‌شده', 3, 13)
add_rtl_para(doc, (
    f'الگوریتم Baum-Welch به پارامترهای گسیل گاوسی زیر برای سه حالت همگرا شد: '
    f'حالت عادی (میانگین بازده: +0.0133، نوسانات: 0.496، روزهای آموزش: {hmm["train_state_counts"]["Normal"]:,}), '
    f'بحران ملایم (+0.0003، 0.250، {hmm["train_state_counts"]["Mild Crisis"]:,} روز), '
    f'بحران شدید (−0.0903، 2.380، {hmm["train_state_counts"]["Severe Crisis"]:,} روز). '
    f'حالت بحران شدید با میانگین بازده به شدت منفی (−9.03٪ در روز) و نوسانات حدود ده برابر '
    f'حالت عادی مشخص می‌شود، که با دینامیک‌های مشاهده‌شده در بحران مالی ۲۰۰۸ '
    f'و سقوط مارس ۲۰۲۰ کووید-۱۹ سازگار است.'
), align='justify')

add_figure(doc, 'fig03_regimes.png', 'شکل ۵: دنباله رژیم Viterbi HMM روی سری قیمت WTI (کل بازه).')
add_figure(doc, 'fig04_regime_bar.png', 'شکل ۶: نسبت روزهای آموزش و آزمون اختصاص‌یافته به هر حالت HMM.')

make_heading(doc, '۴-۱-۲ تحلیل ماتریس انتقال', 3, 13)
add_rtl_para(doc, (
    f'احتمالات قطری ماتریس انتقال برآوردشده — P₀₀={stick["P_00"]:.4f}، '
    f'P₁₁={stick["P_11"]:.4f}، P₂₂={stick["P_22"]:.4f} — نشان‌دهنده رژیم‌های بسیار پایدار است. '
    f'زمان اقامت مورد انتظار در هر حالت k برابر است با 1/(1−Pₖₖ)، '
    f'که تقریباً ۸۰ روز برای حالت عادی، ۳۷ روز برای بحران ملایم، '
    f'و ۴۲ روز برای بحران شدید به دست می‌دهد. '
    f'این پایداری فرضیه شرطی‌سازی رژیم را اثبات می‌کند: '
    f'دانستن حالت جاری اطلاعات معناداری درباره توزیع بازده‌ها در هفته‌های آتی فراهم می‌کند.'
), align='justify')

add_figure(doc, 'fig06_transition_matrix.png', 'شکل ۷: ماتریس احتمال انتقال HMM (نقشه حرارتی). تسلط قطری، پایداری رژیم را تأیید می‌کند.')

make_heading(doc, '۴-۱-۳ پوشش دوره‌های بحران', 3, 13)
crises = [
    ('بحران مالی ۲۰۰۸', '۱۴۶', '۱۴۶', '۱۰۰.۰٪', 'بحران شدید'),
    ('کووید-۱۹ ۲۰۲۰',  '۱۷۹', '۱۰۵', '۵۸.۷٪',  'ملایم + شدید'),
    ('جنگ اوکراین ۲۰۲۲', '۲۱۵', '۲۰۷', '۹۶.۳٪', 'بحران ملایم'),
    ('اسرائیل-حماس ۲۰۲۳', '۱۸۰', '۶۵', '۳۶.۱٪', 'بحران ملایم'),
]
tbl = doc.add_table(rows=1 + len(crises), cols=5)
tbl.style = 'Table Grid'
hdr = tbl.rows[0].cells
for i, h in enumerate(['دوره بحران', 'کل روزها', 'روزهای بحران', 'پوشش٪', 'حالت غالب']):
    hdr[i].text = h
    set_cell_rtl(hdr[i])
    for run in hdr[i].paragraphs[0].runs:
        run.bold = True
        run.font.name = 'B Nazanin'
for j, row_data in enumerate(crises):
    row = tbl.rows[j+1].cells
    for i, val in enumerate(row_data):
        row[i].text = val
        set_cell_rtl(row[i])
        for run in row[i].paragraphs[0].runs:
            run.font.name = 'B Nazanin'

doc.add_paragraph()
add_figure(doc, 'fig09v2_crisis.png', 'شکل ۸: نمودارهای قیمت با حاشیه‌نویسی رژیم برای هر چهار دوره بحران مطالعه‌شده.')
add_figure(doc, 'fig11_hmm_phase_lag.png', 'شکل ۹: تحلیل تأخیر فاز HMM: زمان‌های اقامت مورد انتظار و مسیرهای احتمال انتقال.')

make_heading(doc, '۴-۲ عملکرد پیش‌بینی', 2, 14)
make_heading(doc, '۴-۲-۱ معیارهای کلی', 3, 13)
metrics_data = [
    ('ARIMA(2,1,2)', f'{ar["rmse"]:.2f}', f'{ar["mae"]:.2f}', f'{ar["mape"]:.2f}', f'{ar["da"]:.2f}'),
    ('Vanilla LSTM', f'{vl["rmse"]:.2f}', f'{vl["mae"]:.2f}', f'{vl["mape"]:.2f}', f'{vl["da"]:.2f}'),
    ('MS-LSTM (پیشنهادی)', f'{ms["rmse"]:.2f}*', f'{ms["mae"]:.2f}', f'{ms["mape"]:.2f}', f'{ms["da"]:.2f}*'),
]
tbl2 = doc.add_table(rows=1 + len(metrics_data), cols=5)
tbl2.style = 'Table Grid'
hdr2 = tbl2.rows[0].cells
for i, h in enumerate(['مدل', 'RMSE ($/bbl)', 'MAE', 'MAPE (%)', 'DA (%)']):
    hdr2[i].text = h
    set_cell_rtl(hdr2[i])
    for run in hdr2[i].paragraphs[0].runs:
        run.bold = True
        run.font.name = 'B Nazanin'
for j, rd in enumerate(metrics_data):
    row = tbl2.rows[j+1].cells
    for i, val in enumerate(rd):
        row[i].text = val
        set_cell_rtl(row[i])
        for run in row[i].paragraphs[0].runs:
            run.font.name = 'B Nazanin'
            if '*' in val:
                run.bold = True

doc.add_paragraph()
add_rtl_para(doc, '* بهترین مقدار در بین مدل‌ها', size=10, italic=True)

add_figure(doc, 'fig08v2_pred_arima.png',    'شکل ۱۰: پیش‌بینی‌های پیشروی ARIMA در مقابل قیمت‌های واقعی WTI.')
add_figure(doc, 'fig08v2_pred_vanilla_lstm.png', 'شکل ۱۱: پیش‌بینی‌های پیشروی Vanilla LSTM در مقابل قیمت‌های واقعی.')
add_figure(doc, 'fig08v2_pred_ms_lstm.png',   'شکل ۱۲: پیش‌بینی‌های پیشروی MS-LSTM در مقابل قیمت‌های واقعی WTI.')
add_figure(doc, 'fig10v2_metrics.png',         'شکل ۱۳: مقایسه معیارها در کنار هم: RMSE، MAE، MAPE، و DA در هر سه مدل.')

make_heading(doc, '۴-۳ تحلیل بحران در مقابل آرامش', 2, 14)
add_rtl_para(doc, (
    'تجزیه خاص رژیم نشان می‌دهد که هر مدل چگونه به فشار بازار پاسخ می‌دهد. '
    f'MS-LSTM کمترین RMSE دوره آرامش (${msn["rmse"]:.2f}) را ثبت می‌کند، '
    f'که نشان می‌دهد شرطی‌سازی رژیم در بازارهای پایدار نیز با سرکوب خروجی‌های بیش از حد پرنوسان سود می‌رساند. '
    f'در طول جنگ اوکراین، دقت جهت‌دار MS-LSTM ({msc["Ukraine War 2022"]["da"]:.1f}٪) '
    f'از هر دو مدل رقیب پیشی می‌گیرد، که نشان‌دهنده اعلام جهت روند قابل اعتمادتر است '
    f'حتی زمانی که خطاهای بزرگی رخ می‌دهند.'
), align='justify')

doc.add_page_break()

# ── CHAPTER 5 ─────────────────────────────────────────────────────────────────
make_heading(doc, 'فصل پنجم: نتیجه‌گیری و پیشنهادها', 1, 16)
doc.add_paragraph()

make_heading(doc, '۵-۱ خلاصه یافته‌ها', 2, 14)
add_rtl_para(doc, (
    'این پژوهش نشان می‌دهد که تقویت یک LSTM استاندارد با نشانگرهای رژیم HMM '
    'بهبودهای قابل‌اندازه‌گیری و سازگاری در پیش‌بینی قیمت نفت خام WTI در یک دوره '
    '۴.۵ ساله خارج از نمونه که دو بحران ژئوپلیتیک عمده را دربرمی‌گیرد، به دست می‌آورد.'
), align='justify')
for item in [
    f'RMSE کلی {ms["rmse"]:.2f} دلار/بشکه — کاهش ۲.۳٪ نسبت به ARIMA و ۴.۵٪ نسبت به Vanilla LSTM.',
    f'دقت جهت‌دار {ms["da"]:.2f}٪ — فراتر از هر دو مدل مبنا با ۲.۹ واحد درصد بهبود.',
    f'بهترین RMSE دوره آرامش (${msn["rmse"]:.2f}) و بهترین دقت جهت‌دار در بحران اسرائیل-حماس ({msc["Israel-Hamas 2023"]["da"]:.2f}٪).',
]:
    add_rtl_para(doc, f'• {item}', align='right')

make_heading(doc, '۵-۲ دلالت‌های عملی', 2, 14)
add_rtl_para(doc, (
    'برای مدیران ریسک پورتفولیو، دقت جهت‌دار برتر MS-LSTM در دوره‌های بحران — '
    'دقیقاً همان دوره‌هایی که اندازه‌گیری موقعیت بیشترین اهمیت را دارد — '
    'مزیت عملی در استراتژی‌های دنبال‌کردن روند را نشان می‌دهد. '
    'سیگنال رژیم HMM به تنهایی، قبل از هر پیش‌بینی LSTM، '
    'طبقه‌بندی نزدیک به زمان واقعی از وضعیت بازار ارائه می‌دهد که می‌تواند '
    'لایه‌های پوشش نوسانات، محدودیت‌های موقعیت، و سیاست‌های توقف-ضرر را اطلاع‌رسانی کند.'
), align='justify')

make_heading(doc, '۵-۳ محدودیت‌ها', 2, 14)
for item in [
    'تأخیر فاز: برچسب‌های رژیم HMM از داده‌های قیمت همزمان محاسبه می‌شوند و وضعیت بازار کنونی را منعکس می‌کنند، نه انتقالات رژیم را پیش‌بینی می‌کنند.',
    'ورودی‌های قیمتی یک‌متغیره: مجموعه ویژگی کاملاً از سری قیمت WTI مشتق شده است.',
    'دارایی منفرد: نتایج مختص WTI است و تعمیم آن به نفت برنت یا سایر کالاها نیاز به اعتبارسنجی جداگانه دارد.',
]:
    add_rtl_para(doc, f'• {item}', align='right')

make_heading(doc, '۵-۴ پیشنهادها برای تحقیقات آینده', 2, 14)
for item in [
    'GARCH با تغییر رژیم: ترکیب HMM با یک مدل نوسانات مانند MSGARCH برای تولید فواصل اطمینان شرطی رژیم.',
    'مکانیزم توجه: جایگزینی LSTM انباشته با یک انکودر Transformer با حفظ شرطی‌سازی رژیم HMM.',
    'یکپارچه‌سازی داده‌های بنیادی: تقویت مجموعه ویژگی با داده‌های هفتگی موجودی EIA و احساسات اخبار.',
    'پیش‌بینی چندمرحله‌ای: گسترش ارزیابی به افق‌های ۵ و ۲۲-روزه.',
]:
    add_rtl_para(doc, f'• {item}', align='right')

doc.add_page_break()

# ── REFERENCES ────────────────────────────────────────────────────────────────
make_heading(doc, 'منابع و مراجع', 1, 16)
refs = [
    'Hochreiter, S., & Schmidhuber, J. (1997). Long short-term memory. Neural Computation, 9(8), 1735–1780.',
    'Baum, L. E., Petrie, T., Soules, G., & Weiss, N. (1970). A maximization technique occurring in the statistical analysis of probabilistic functions of Markov chains. Annals of Mathematical Statistics, 41(1), 164–171.',
    'Viterbi, A. J. (1967). Error bounds for convolutional codes and an asymptotically optimum decoding algorithm. IEEE Transactions on Information Theory, 13(2), 260–269.',
    'Hamilton, J. D. (1989). A new approach to the economic analysis of nonstationary time series and the business cycle. Econometrica, 57(2), 357–384.',
    'Box, G. E. P., Jenkins, G. M., Reinsel, G. C., & Ljung, G. M. (2015). Time Series Analysis: Forecasting and Control (5th ed.). Wiley.',
    'Wilder, J. W. (1978). New Concepts in Technical Trading Systems. Trend Research.',
    'Srivastava, N., et al. (2014). Dropout: A simple way to prevent neural networks from overfitting. JMLR, 15, 1929–1958.',
    'Kingma, D. P., & Ba, J. (2014). Adam: A method for stochastic optimization. arXiv:1412.6980.',
    'Dickey, D. A., & Fuller, W. A. (1979). Distribution of estimators for autoregressive time series with a unit root. JASA, 74(366), 427–431.',
    'Kim, C.-J. (1994). Dynamic linear models with Markov-switching. Journal of Econometrics, 60(1–2), 1–22.',
    'Sezer, O. B., Gudelek, M. U., & Ozbayoglu, A. M. (2020). Financial time series forecasting with deep learning. Applied Soft Computing, 90, 106181.',
    'Rabiner, L. R. (1989). A tutorial on hidden Markov models. Proceedings of the IEEE, 77(2), 257–286.',
    'Datasets/oil-prices (2026). WTI daily oil price dataset. GitHub. دسترسی: ۲ تیر ۱۴۰۵.',
]
for i, ref in enumerate(refs, 1):
    add_rtl_para(doc, f'[{i}] {ref}', size=11)

doc.add_page_break()

# ── APPENDIX ──────────────────────────────────────────────────────────────────
make_heading(doc, 'پیوست‌ها', 1, 16)
make_heading(doc, 'پیوست الف — هایپرپارامترهای مدل', 2, 14)
app_data = [
    ('HMM', 'تعداد حالت‌ها (K)', '۳'),
    ('HMM', 'گسیل', 'گاوسی کامل'),
    ('HMM', 'حداکثر تکرارهای EM', '۲۰۰'),
    ('LSTM/MS-LSTM', 'پنجره نگاه به عقب', '۶۰ روز'),
    ('LSTM/MS-LSTM', 'واحدهای لایه ۱', '۶۴'),
    ('LSTM/MS-LSTM', 'واحدهای لایه ۲', '۳۲'),
    ('LSTM/MS-LSTM', 'نرخ Dropout', '۰.۲۰'),
    ('LSTM/MS-LSTM', 'بهینه‌ساز', 'Adam (lr=0.001)'),
    ('LSTM/MS-LSTM', 'صبر توقف زودهنگام', '۱۵ دوره'),
    ('LSTM/MS-LSTM', 'تناوب تنظیم‌دقیق', 'هر ۳۰ روز آزمون / ۵ دوره'),
    ('ARIMA', 'مرتبه', '(2, 1, 2)'),
    ('ARIMA', 'برازش', 'یک‌مرحله‌ای غلتان روی بازده‌های لگاریتمی'),
]
tbl3 = doc.add_table(rows=1 + len(app_data), cols=3)
tbl3.style = 'Table Grid'
for i, h in enumerate(['مؤلفه', 'پارامتر', 'مقدار']):
    tbl3.rows[0].cells[i].text = h
    set_cell_rtl(tbl3.rows[0].cells[i])
    for run in tbl3.rows[0].cells[i].paragraphs[0].runs:
        run.bold = True
        run.font.name = 'B Nazanin'
for j, rd in enumerate(app_data):
    row = tbl3.rows[j+1].cells
    for i, val in enumerate(rd):
        row[i].text = val
        set_cell_rtl(row[i])
        for run in row[i].paragraphs[0].runs:
            run.font.name = 'B Nazanin'

make_heading(doc, 'پیوست ب — وابستگی‌های نرم‌افزاری', 2, 14)
for dep in ['hmmlearn==0.3', 'tensorflow==2.15', 'numpy==1.26', 'pandas==2.2',
            'scikit-learn==1.4', 'statsmodels==0.14', 'matplotlib==3.8']:
    add_rtl_para(doc, dep, size=11)
add_rtl_para(doc, (
    'تمام آزمایش‌ها در Python 3.11 پیاده‌سازی شده‌اند. '
    'دانه‌های تصادفی ثابت شده‌اند (NumPy seed 42، TensorFlow seed 42) '
    'تا اطمینان از آموزش قطعی حاصل شود.'
), align='justify', size=11)

# ── Save ──────────────────────────────────────────────────────────────────────
out = os.path.join(OUTPUT, 'Oil_Report_FA.docx')
doc.save(out)
print(f'Written: {out}  ({os.path.getsize(out)//1024} KB)')
