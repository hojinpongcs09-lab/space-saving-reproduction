import struct
import sys
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml import parse_xml
from pptx.util import Inches, Pt

REPORT_DIR = Path(__file__).resolve().parent
REPO_DIR = REPORT_DIR.parent
INT_DIR = REPO_DIR / "SpaceSaving_CountSketch_Integrated"
NC_DIR = INT_DIR / "results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis"

TOTAL_PAGES = 14

# Color palette: Clean Academic Tech
NAVY = RGBColor(0x0F, 0x25, 0x37)
NAVY_MID = RGBColor(0x1E, 0x3A, 0x5F)
TEAL = RGBColor(0x0D, 0x94, 0x88)
TEAL_LIGHT = RGBColor(0xE6, 0xF7, 0xF5)
BLUE = RGBColor(0x25, 0x63, 0xEB)
BLUE_LIGHT = RGBColor(0xEF, 0xF6, 0xFF)
AMBER = RGBColor(0xD9, 0x77, 0x06)
AMBER_LIGHT = RGBColor(0xFE, 0xF3, 0xC7)
AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
RED_SOFT = RGBColor(0xDC, 0x26, 0x26)
RED_LIGHT = RGBColor(0xFE, 0xE2, 0xE2)
GREEN = RGBColor(0x16, 0xA3, 0x4A)
GREEN_LIGHT = RGBColor(0xDC, 0xFC, 0xE7)
SLATE_DARK = RGBColor(0x1E, 0x29, 0x3B)
SLATE_MID = RGBColor(0x47, 0x55, 0x69)
SLATE_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_MAIN = "Microsoft JhengHei"
FONT_MONO = "Consolas"


def disable_shadow(shape):
    shape.shadow.inherit = False


def set_dash(shape, dash_val="dash"):
    ln = shape.line._get_or_add_ln()
    ln.append(parse_xml(f'<a:prstDash xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" val="{dash_val}"/>'))


def set_slide_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title, subtitle, page_num, total_pages=TOTAL_PAGES):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.10))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    disable_shadow(bar)

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.22), Inches(12.23), Inches(0.52))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT_MAIN
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = NAVY

    if subtitle:
        sb = slide.shapes.add_textbox(Inches(0.55), Inches(0.75), Inches(12.23), Inches(0.32))
        stf = sb.text_frame
        stf.word_wrap = True
        stf.margin_left = stf.margin_top = stf.margin_right = stf.margin_bottom = 0
        sp = stf.paragraphs[0]
        sp.text = subtitle
        sp.font.name = FONT_MAIN
        sp.font.size = Pt(12.0)
        sp.font.color.rgb = SLATE_MID

    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.12), Inches(12.23), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()
    disable_shadow(line)

    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.13), Inches(10.5), Inches(0.26))
    ftf = ft.text_frame
    ftf.margin_left = ftf.margin_top = ftf.margin_bottom = 0
    fp = ftf.paragraphs[0]
    fp.text = "SDNFV 期末專題｜Block-based Windowed Space-Saving for Recent Top-k Flow Monitoring"
    fp.font.name = FONT_MAIN
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = SLATE_MID

    pg = slide.shapes.add_textbox(Inches(11.8), Inches(7.13), Inches(0.98), Inches(0.26))
    pgf = pg.text_frame
    pgf.margin_right = pgf.margin_top = pgf.margin_bottom = 0
    pgp = pgf.paragraphs[0]
    pgp.text = f"{page_num} / {total_pages}"
    pgp.alignment = PP_ALIGN.RIGHT
    pgp.font.name = FONT_MAIN
    pgp.font.size = Pt(9.5)
    pgp.font.bold = True
    pgp.font.color.rgb = NAVY


def add_card(slide, left, top, width, height, title=None, bullets=None, fill_color=SLATE_LIGHT,
             border_color=BORDER, title_color=NAVY, title_size=14.5, body_size=12.0,
             accent_top=None, space_after=5.0, line_spacing=1.18, v_align=MSO_ANCHOR.TOP,
             title_align=PP_ALIGN.LEFT):
    radius = min(0.08, width * 0.25, height * 0.25)
    outer_adj = min(0.5, radius / min(width, height))

    if accent_top:
        bar_h = radius
        cap_h = min(height, 2.0 * radius)
        cap = slide.shapes.add_shape(
            MSO_SHAPE.ROUND_2_SAME_RECTANGLE,
            Inches(left), Inches(top), Inches(width), Inches(cap_h)
        )
        cap.adjustments[0] = min(0.5, radius / min(width, cap_h))
        cap.adjustments[1] = 0.0
        cap.fill.solid()
        cap.fill.fore_color.rgb = accent_top
        cap.line.fill.background()
        disable_shadow(cap)

        body_h = height - bar_h
        body = slide.shapes.add_shape(
            MSO_SHAPE.ROUND_2_SAME_RECTANGLE,
            Inches(left), Inches(top + bar_h), Inches(width), Inches(body_h)
        )
        body.adjustments[0] = 0.0
        body.adjustments[1] = min(0.5, radius / min(width, body_h))
        body.fill.solid()
        body.fill.fore_color.rgb = fill_color
        body.line.fill.background()
        disable_shadow(body)

        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(left), Inches(top), Inches(width), Inches(height)
        )
        shape.adjustments[0] = outer_adj
        shape.fill.background()
        shape.line.color.rgb = border_color
        shape.line.width = Pt(1.2)
        disable_shadow(shape)
        pad_top = 0.14
    else:
        shape = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(left), Inches(top), Inches(width), Inches(height)
        )
        shape.adjustments[0] = outer_adj
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
        shape.line.color.rgb = border_color
        shape.line.width = Pt(1.2)
        disable_shadow(shape)
        pad_top = 0.12

    if title or bullets:
        tb = slide.shapes.add_textbox(
            Inches(left + 0.18), Inches(top + pad_top),
            Inches(width - 0.36), Inches(height - pad_top - 0.10)
        )
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = v_align
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        first = True
        if title:
            p = tf.paragraphs[0]
            p.text = title
            p.alignment = title_align
            p.font.name = FONT_MAIN
            p.font.size = Pt(title_size)
            p.font.bold = True
            p.font.color.rgb = title_color
            p.space_after = Pt(space_after + 1.5 if bullets else 0)
            first = False

        if bullets:
            for idx_b, item in enumerate(bullets):
                p = tf.paragraphs[0] if first else tf.add_paragraph()
                first = False
                p.alignment = PP_ALIGN.LEFT
                if isinstance(item, tuple):
                    lead, rest = item
                    r1 = p.add_run()
                    r1.text = lead
                    r1.font.name = FONT_MAIN
                    r1.font.size = Pt(body_size)
                    r1.font.bold = True
                    r1.font.color.rgb = SLATE_DARK
                    r2 = p.add_run()
                    r2.text = rest
                    r2.font.name = FONT_MAIN
                    r2.font.size = Pt(body_size)
                    r2.font.color.rgb = SLATE_DARK
                else:
                    p.text = item
                    p.font.name = FONT_MAIN
                    p.font.size = Pt(body_size)
                    p.font.color.rgb = SLATE_DARK
                p.space_after = Pt(0 if idx_b == len(bullets) - 1 else space_after)
                p.line_spacing = line_spacing
    return shape


def add_table(slide, left, top, width, height, headers, rows, col_widths=None,
              font_size=10.5, highlight_rows=None, col_aligns=None, header_h=None):
    highlight_rows = highlight_rows or {}
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)

    if header_h is not None:
        tbl.rows[0].height = Inches(header_h)
        rem_h = (height - header_h) / max(1, len(rows))
        for r_i in range(len(rows)):
            tbl.rows[r_i + 1].height = Inches(rem_h)

    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.06)
        cell.margin_right = Inches(0.06)
        cell.margin_top = Inches(0.03)
        cell.margin_bottom = Inches(0.03)
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = h
        p.alignment = PP_ALIGN.CENTER
        p.font.name = FONT_MAIN
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows):
        bg = highlight_rows.get(r_idx, WHITE if r_idx % 2 == 0 else SLATE_LIGHT)
        for c, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            tf = cell.text_frame
            tf.word_wrap = True
            lines = str(val).split("\n")
            align = col_aligns[c] if col_aligns else (PP_ALIGN.CENTER if c > 0 else PP_ALIGN.LEFT)
            for l_idx, line_txt in enumerate(lines):
                p = tf.paragraphs[0] if l_idx == 0 else tf.add_paragraph()
                p.text = line_txt
                p.alignment = align
                p.font.name = FONT_MAIN
                p.font.size = Pt(font_size)
                p.font.bold = (c == 0)
                p.font.color.rgb = SLATE_DARK
                p.line_spacing = 1.12
                if l_idx < len(lines) - 1:
                    p.space_after = Pt(2.0)
    return tbl_shape


def add_picture_fit(slide, img_path: Path, left, top, max_w, max_h):
    if not img_path.exists():
        raise FileNotFoundError(f"Missing image: {img_path}")
    data = img_path.read_bytes()
    w_px, h_px = struct.unpack(">II", data[16:24])
    aspect = w_px / h_px
    box_aspect = max_w / max_h
    if aspect >= box_aspect:
        w = max_w
        h = max_w / aspect
    else:
        h = max_h
        w = max_h * aspect
    x = left + (max_w - w) / 2.0
    y = top + (max_h - h) / 2.0
    return slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_label(slide, left, top, width, height, text, size=9.5, bold=False, color=SLATE_DARK, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = align
    p.font.name = FONT_MAIN
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    return tb


def set_notes(slide, text):
    notes = slide.notes_slide
    notes.notes_text_frame.text = text


def build_presentation(out_path: Path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # P1: Cover Slide
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, NAVY)
    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()
    disable_shadow(accent)

    pill = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.85), Inches(0.85), Inches(5.35), Inches(0.46))
    pill.adjustments[0] = 0.45
    pill.fill.solid()
    pill.fill.fore_color.rgb = NAVY_MID
    pill.line.color.rgb = TEAL
    pill.line.width = Pt(1.2)
    disable_shadow(pill)
    ptf = pill.text_frame
    ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = ptf.paragraphs[0]
    pp.text = "SDNFV 軟體定義網路及網路功能虛擬化｜期末專題"
    pp.alignment = PP_ALIGN.CENTER
    pp.font.name = FONT_MAIN
    pp.font.size = Pt(13)
    pp.font.bold = True
    pp.font.color.rgb = RGBColor(0x5E, 0xEA, 0xD4)

    tb = s1.shapes.add_textbox(Inches(0.85), Inches(1.58), Inches(11.6), Inches(1.75))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = 0
    p = tf.paragraphs[0]
    p.text = "Block-based Windowed Space-Saving\nfor Recent Top-k Flow Monitoring"
    p.font.name = FONT_MAIN
    p.font.size = Pt(38)
    p.font.bold = True
    p.font.color.rgb = WHITE
    p.line_spacing = 1.15

    sb = s1.shapes.add_textbox(Inches(0.85), Inches(3.48), Inches(11.6), Inches(0.52))
    stf = sb.text_frame
    stf.word_wrap = True
    stf.margin_left = stf.margin_top = 0
    sp = stf.paragraphs[0]
    sp.text = "Accuracy, Certification, and Resource Trade-offs"
    sp.font.name = FONT_MAIN
    sp.font.size = Pt(21)
    sp.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    div = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(4.22), Inches(11.63), Inches(0.03))
    div.fill.solid()
    div.fill.fore_color.rgb = TEAL
    div.line.fill.background()
    disable_shadow(div)

    members = [
        ("Akhilesh1004（學號待補）", "Part 1–3 核心演算法、Challenging 負載、實體機 Container 全實驗、MAWI Trace、Batch Benchmark 與 Correctness Audit"),
        ("何錦鵬（學號待補）", "Repo 建置、FSP/FSW 文獻對照、手算視窗驗證案例與 Linux ARM64 VM 序列基準重跑"),
        ("李曄（學號待補）", "期末整合書面報告、14 頁簡報製作、跨實驗數據核對與 RQ1–RQ5 結論統整"),
    ]
    for idx, (name, role) in enumerate(members):
        x = 0.85 + idx * 3.96
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.60), Inches(3.71), Inches(1.78))
        card.adjustments[0] = 0.05
        card.fill.solid()
        card.fill.fore_color.rgb = NAVY_MID
        card.line.color.rgb = RGBColor(0x33, 0x4E, 0x68)
        card.line.width = Pt(1.2)
        disable_shadow(card)
        ctf = card.text_frame
        ctf.word_wrap = True
        ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
        ctf.margin_left = Inches(0.20)
        ctf.margin_right = Inches(0.20)
        ctf.margin_top = Inches(0.12)
        ctf.margin_bottom = Inches(0.12)
        p1 = ctf.paragraphs[0]
        p1.text = name
        p1.alignment = PP_ALIGN.LEFT
        p1.font.name = FONT_MAIN
        p1.font.size = Pt(14.5)
        p1.font.bold = True
        p1.font.color.rgb = RGBColor(0x5E, 0xEA, 0xD4)
        p1.space_after = Pt(6)
        p2 = ctf.add_paragraph()
        p2.text = role
        p2.alignment = PP_ALIGN.LEFT
        p2.font.name = FONT_MAIN
        p2.font.size = Pt(11.5)
        p2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
        p2.line_spacing = 1.28

    ft = s1.shapes.add_textbox(Inches(0.85), Inches(6.72), Inches(11.63), Inches(0.36))
    ftf = ft.text_frame
    ftf.margin_left = ftf.margin_top = 0
    fp = ftf.paragraphs[0]
    fp.text = "NYCU SDNFV Final Project  |  實體機 Linux Container 正式實驗最終整合版（run 20261207T151750Z-dbe7258）"
    fp.font.name = FONT_MAIN
    fp.font.size = Pt(11)
    fp.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
    set_notes(s1, "各位老師、助教大家好，我們這組的期末專題主題是 Block-based Windowed Space-Saving for Recent Top-k Flow Monitoring，探討有限計數器預算下，近期熱門 Flow 偵測在準確度、可認證性與資源成本之間的取捨。本次簡報已完整整合實體 Linux 主機受限 Container 的最終實驗、MAWI 真實網路 Trace 與 Batch-timed Benchmark。")

    # =========================================================================
    # P2: Motivation & Research Question
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2, WHITE)
    add_header(s2, "研究動機與核心問題", "聚焦於 Sliding Window 近期 Top-k 監控，解決累積型摘要的舊歷史汙染問題", 2)
    add_card(s2, 0.55, 1.36, 5.85, 5.54, title="為什麼需要 Sliding Window 近期 Top-k？", bullets=[
        ("即時監控痛點：", "SDN/NFV 流量工程、擁塞緩解與異常偵測須掌握「最近一段時間」最熱門 Flow，而非開機至今累積總量。"),
        ("原始 Space-Saving 的侷限：", "ICDT 2005 方法單調累加整段歷史、無法扣除過期封包；流量切換時舊熱門 Flow 長期佔據排名，導致嚴重延遲。"),
        ("精確滑動視窗成本過高：", "維護逐封包 FIFO 與完整雜湊表（Exact Sliding Window）需隨視窗 W 線性耗費記憶體，僅適合作為評估用 Oracle。"),
        ("本專題解法與比較：", "以「最近 W 筆封包」切分 B 區塊整塊淘汰，並系統比較 Cumulative、Periodic-Reset、Naive 與 Bound-Aware 的優缺點。"),
    ], fill_color=SLATE_LIGHT, accent_top=NAVY, title_size=15.5, body_size=13.2, space_after=10.0, line_spacing=1.26, v_align=MSO_ANCHOR.TOP)

    add_card(s2, 6.68, 1.36, 6.10, 2.72, title="核心研究問題（Research Question）", bullets=[
        ("英文定義：", "Under a fixed counter budget, how do block granularity and summary aggregation strategies affect the accuracy, certifiability, detection delay, and processing overhead of recent Top-k flow monitoring?"),
        ("一句話白話：", "在固定 Counter 預算 M 下，區塊切分粒度（B）與摘要合併策略，如何影響近期 Top-k 偵測的準確率、可認證性、切換延遲與執行成本？"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL, title_size=15, body_size=12.4, space_after=8.0, line_spacing=1.24, v_align=MSO_ANCHOR.TOP)

    pillars = [
        ("1. 準確度與延遲", ["• Tie-aware Recall", "• All-query / Aligned", "• A3/A6 相位 & MAWI"], BLUE, BLUE_LIGHT),
        ("2. 結果可認證性", ["• 保守上下界 [L, U]", "• 嚴格 Top-k 成員認證", "• 44,078 認證 100% 正確"], TEAL, TEAL_LIGHT),
        ("3. 處理與空間成本", ["• 實體機 Batch 計時", "• 破除逐筆計時偏差", "• 常駐結構與查詢比例"], AMBER, AMBER_BG),
    ]
    for i, (ptitle, pbullets, pcol, pbg) in enumerate(pillars):
        add_card(s2, 6.68 + i * 2.08, 4.30, 1.94, 2.60, title=ptitle, bullets=pbullets,
                 fill_color=pbg, border_color=pcol, title_color=pcol, accent_top=pcol,
                 title_size=12.8, body_size=10.3, space_after=9.0, line_spacing=1.25, v_align=MSO_ANCHOR.TOP)
    set_notes(s2, "在 SDN/NFV 網路流量監控中，我們關心的是最近一段時間誰正在消耗頻寬，而不是開機至今的歷史累積排名。原始 Space-Saving 雖能壓縮記憶體，但計數單調累加、無法扣除過期封包。我們提出以最近 W 筆封包切分區塊的 Block-based Windowed Space-Saving，並在固定預算 M 下透過三大維度與五個具體研究子問題 RQ1–RQ5 進行全面評估。")

    # =========================================================================
    # P3: Three Parts Overview
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3, WHITE)
    add_header(s3, "專題三大組成與原論文重現界線", "由原論文重現出發，延伸至固定預算敏感度與實體機全套滑動視窗實驗", 3)
    parts = [
        ("Part 1｜原論文部分重現", "基礎驗證", NAVY, SLATE_LIGHT, [
            ("目標：", "重現 ICDT 2005 Figure 6（Space-Saving vs. CountSketch）。"),
            ("參數：", "N=10M、A=10K、k=100、Zipf α = 0–3（3 seeds）。"),
            ("指標：", "Precision、Recall（含 Tie-aware）、Runtime、Memory。"),
        ]),
        ("Part 2｜Counter 預算敏感度", "資源行為補充", BLUE, BLUE_LIGHT, [
            ("目標：", "單獨比較 Space-Saving 不同預算配置之表現。"),
            ("對照：", "α-specific 理論配置 vs. 固定 M ∈ {500, 1K, 2K, 4K, 8K, 10K}。"),
            ("價值：", "釐清低偏度（α < 1）與高偏度（α ≥ 1.5）的資源敏感度。"),
        ]),
        ("Part 3｜Block-based Windowed", "核心研究延伸", TEAL, TEAL_LIGHT, [
            ("方法：", "比較 Cumulative、Periodic-Reset、Naive 與 Bound-Aware（B=2, 4, 8）。"),
            ("負載：", "原 4 情境（1,728 列）＋5 Challenging（2,160 列）＋Sweep＋A3/A4/A6＋MAWI A5。"),
            ("效能：", "實體機單核 P-core Batch-timed Benchmark。"),
        ]),
    ]
    for i, (title, role, col, bg, blts) in enumerate(parts):
        add_card(s3, 0.55 + i * 4.18, 1.38, 3.90, 3.30, title=f"{title}\n（{role}）", bullets=blts,
                 fill_color=bg, border_color=col, title_color=col, accent_top=col,
                 title_size=14.5, body_size=12.4, space_after=8.0, line_spacing=1.24, v_align=MSO_ANCHOR.MIDDLE)
    add_card(s3, 0.55, 4.92, 12.23, 1.98, title="Part 1 與原論文（ICDT 2005）之具體差異聲明", bullets=[
        ("部分重現：", "獨立以 C++17 實作 Space-Saving（LCU 雙向鏈結桶）與 CountSketch（7×8192 簽名雜湊＋median-of-three），未實作 Probabilistic-InPlace，非原作者原始碼。"),
        ("參數與退回政策：", "A=10,000、Vose Alias IID Zipf 與 CountSketch 維度皆為自選；Theorem 7 基於無雜訊 Zipf 模型，且 α < 1 退回全字母表、α = 1.0 截斷（α ≤ 1 非等記憶體比較）；至 α ≥ 2.0 空間方勝過 CountSketch。"),
    ], fill_color=AMBER_BG, border_color=AMBER, title_color=AMBER, accent_top=AMBER,
             title_size=14.2, body_size=12.0, space_after=7.0, line_spacing=1.24, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s3, "整個專題分為三個部分：Part 1 是原論文 Figure 6 的方法對齊部分重現，Part 2 補充 Space-Saving 在不同計數器預算下的敏感度，Part 3 是核心研究，本次已補齊 6 預算含 Periodic-Reset、5 種預先登記的 Challenging Workloads、A3/A4/A6 補充實驗、MAWI 真實 Trace 與實體機 Batch Benchmark。")

    # =========================================================================
    # P4: Literature Comparison & NOT Full FSW
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4, WHITE)
    add_header(s4, "相關文獻比較與定位：本專案不是完整重現 FSW", "參考 Homem & Carvalho (2011) 與近期滑動視窗文獻，嚴格區分架構與理論保證邊界", 4)
    headers4 = ["比較項目", "論文 FSP（2011, Sec. 3）", "論文 FSW（2011, Sec. 4）", "本專題方法（Block-based）"]
    rows4 = [
        ["底層演算法", "Filtered Space-Saving（FSS）", "Filtered Space-Saving（FSS）", "原始 Space-Saving（無雜湊過濾器）"],
        ["視窗定義", "時間視窗（多個時間子視窗）", "時間視窗（多個時間子視窗）", "封包數視窗（最近 W 筆切為 B 區塊）"],
        ["資料保存結構", "分區列表、活動列表與過濾器", "監控項目與過濾器各維護時間直方圖", "B 份獨立 SpaceSaving(M/B) Ring Buffer"],
        ["資料過期機制", "移除過期分區的計數貢獻", "輪替直方圖桶、批次扣除過期貢獻", "整塊淘汰：新區塊覆寫最舊摘要"],
        ["查詢與保證", "合併分區或查詢全域維護列表", "直接讀取持續維護的監控列表", "僅限區塊邊界查詢；合併區間並嚴格認證"],
    ]
    add_table(s4, 0.55, 1.34, 12.23, 2.86, headers4, rows4,
              col_widths=[1.75, 3.35, 3.55, 3.58], font_size=10.6, header_h=0.44,
              col_aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.LEFT])
    add_card(s4, 0.55, 4.38, 7.50, 2.54, title="關鍵聲明：為何本專案「不是完整重現 FSW」？", bullets=[
        ("1. 架構與視窗語義不同：", "FSW 依賴 FSS 雜湊過濾與時間直方圖；本專題為原始 Space-Saving 封包數視窗，到達速率變動時兩者不可等同。"),
        ("2. 不能直接搬用 FSW 定理：", "FSW 正確性證明依賴其過濾與直方圖扣減規則；本專題改由獨立區塊上下界疊加推導＋精確視窗差分驗證確保零違規。"),
        ("3. 誠實研究定位：", "不宣稱首次提出滑動視窗、區塊淘汰或摘要合併，而是固定預算下之整合實作與受控取捨分析。"),
    ], fill_color=AMBER_BG, border_color=AMBER, title_color=AMBER, accent_top=AMBER,
             title_size=13.8, body_size=11.3, space_after=6.5, line_spacing=1.20, v_align=MSO_ANCHOR.MIDDLE)
    add_card(s4, 8.28, 4.38, 4.50, 2.54, title="其他相關文獻任務區隔（摘要對照）", bullets=[
        ("Floating Top-k (2019)：", "支援查詢時任意視窗長度；本專題僅支援固定 W 區塊對齊。"),
        ("Memento (2018)：", "門檻型 Heavy Hitter / HHH，非固定 k Top-k 排序認證。"),
        ("Expiration Filter (2025)：", "硬體交換器單筆自清理；本專題為 CPU 整塊淘汰原型。"),
        ("Mergeable Summaries (2013)：", "探討重壓縮可合併定理；本專題為查詢時保守區間加總。"),
    ], fill_color=SLATE_LIGHT, border_color=NAVY_MID, title_color=NAVY, accent_top=NAVY_MID,
             title_size=13.5, body_size=10.4, space_after=5.0, line_spacing=1.18, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s4, "我們特別精讀了 Homem & Carvalho 2011 年論文全文。FSW 建立在 Filtered Space-Saving 與時間直方圖之上；而我們保留原始 Space-Saving，將最近 W 筆封包切成 B 個區塊，以 Ring Buffer 整塊淘汰。因此明確聲明這不是 FSW 完整重現，也不能直接搬用 FSW 定理。另外如 Floating Top-k、Memento 與 Expiration Filter 僅列為相關研究對照，未實作為 Baseline。")

    # =========================================================================
    # P5: Core Method & Four Baselines
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5, WHITE)
    add_header(s5, "核心方法：Block-based Windowed Space-Saving", "以 Ring Buffer 整塊淘汰維護最近 W 筆封包，並在固定預算 M 下對比四種方法家族", 5)
    steps = [
        ("1. 封包流入", "Flow ID 進入\n僅更新當前槽位\nblocks_[slot]", NAVY),
        ("2. 區塊計數", "每區塊負責 W/B 筆\n分配 M/B 計數器\n彼此互不重疊", BLUE),
        ("3. 整塊淘汰", "收滿 W/B 筆後\n下一筆輪替槽位\n覆寫最舊摘要", TEAL),
        ("4. 邊界保護", "僅 t ≥ W 且\nt mod (W/B) == 0\n允許執行查詢", AMBER),
        ("5. 合併查詢", "聚合 B 份摘要\n計算 [L, U] 與 U_unseen\n輸出認證結果", NAVY_MID),
    ]
    for i, (st, sbody, col) in enumerate(steps):
        x = 0.55 + i * 2.52
        box = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.42), Inches(2.15), Inches(2.05))
        box.adjustments[0] = 0.08
        box.fill.solid()
        box.fill.fore_color.rgb = col
        box.line.fill.background()
        disable_shadow(box)
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.12)
        p1 = tf.paragraphs[0]
        p1.text = st
        p1.alignment = PP_ALIGN.CENTER
        p1.font.name = FONT_MAIN
        p1.font.size = Pt(14.5)
        p1.font.bold = True
        p1.font.color.rgb = WHITE
        p1.space_after = Pt(8)
        p2 = tf.add_paragraph()
        p2.text = sbody
        p2.alignment = PP_ALIGN.CENTER
        p2.font.name = FONT_MAIN
        p2.font.size = Pt(11.6)
        p2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
        p2.line_spacing = 1.25
        if i < len(steps) - 1:
            arr = s5.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.20), Inches(2.28), Inches(0.27), Inches(0.32))
            arr.fill.solid()
            arr.fill.fore_color.rgb = SLATE_MID
            arr.line.fill.background()
            disable_shadow(arr)

    add_label(s5, 0.55, 3.74, 12.23, 0.34,
              "Part 3 評估之四種方法家族（相同總預算 M；ExactSlidingWindow 僅作評估用 Oracle，不計入成本）",
              size=13.5, bold=True, color=NAVY)

    methods = [
        ("Cumulative\nSpace-Saving", SLATE_MID, SLATE_LIGHT, [
            "• 單一 M 計數器結構",
            "• 累加全部歷史封包",
            "• 作為「不遺忘舊歷史」之對照組",
            "• 認證：N/A（保證針對全串流）",
        ]),
        ("Periodic-Reset\n(Tumbling Window)", AMBER, AMBER_BG, [
            "• 單一 M 計數器結構",
            "• t=nW 先查詢，第 nW+1 筆清空",
            "• 中間查詢點僅涵蓋目前區間",
            "• 同步報告 All-query / Aligned / 非對齊",
        ]),
        ("Naive Block Merge\n(B = 2, 4, 8)", BLUE, BLUE_LIGHT, [
            "• M 平分給 B 份摘要（M/B）",
            "• 直接加總各區塊估計計數",
            "• 缺席區塊直接視作 0",
            "• 認證：N/A（無保守頻率界限）",
        ]),
        ("Bound-Aware Merge\n(區間合併與認證)", TEAL, TEAL_LIGHT, [
            "• M 平分給 B 份摘要（M/B）",
            "• 加總每區塊 [L_b, U_b] 與 U_unseen",
            "• 以區間中點排序 Top-k",
            "• 輸出嚴格成員與順序認證",
        ]),
    ]
    for i, (mt, mc, mbg, mblt) in enumerate(methods):
        add_card(s5, 0.55 + i * 3.11, 4.18, 2.90, 2.72, title=mt, bullets=mblt,
                 fill_color=mbg, border_color=mc, title_color=mc, accent_top=mc,
                 title_size=13.8, body_size=11.4, space_after=6.5, line_spacing=1.22, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s5, "這是我們的核心架構。上方展示 Ring Buffer 如何把最近 W 筆封包切成 B 個區塊，每收滿 W/B 筆就在下一筆覆寫最舊槽位，並只允許在區塊邊界查詢以確保涵蓋完整 W 筆。下方是相同預算 M 下的四種比較方法：Cumulative 與 Periodic-Reset 的每查詢最近視窗認證皆定為不適用（N/A），Naive 與 Bound-Aware 共享底層區塊更新結構，僅在查詢合併階段不同。")

    # =========================================================================
    # P6: Conservative Bound Merge & Certification
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6, WHITE)
    add_header(s6, "保守頻率上下界合併與嚴格認證機制", "以區間中點排序、以嚴格區間分離證明 Top-k 成員正確性；「未認證」不等於「錯誤」", 6)
    add_card(s6, 0.55, 1.36, 6.18, 5.56, title="跨區塊保守頻率區間推導", bullets=[
        ("1. 單區塊區間 [L_b(x), U_b(x)]：", ""),
        ("   • 區塊有追蹤：", "L_b(x) = c_b(x) − e_b(x) ， U_b(x) = c_b(x)"),
        ("   • 未追蹤（區塊已滿）：", "L_b(x) = 0 ， U_b(x) = min_b（區塊最小計數）"),
        ("   • 未追蹤（區塊未滿）：", "L_b(x) = 0 ， U_b(x) = 0（保證未曾出現）"),
        ("2. 全視窗加總（區塊互不重疊）：", "L(x) = Σ L_b(x)  ≤  f_W(x)  ≤  Σ U_b(x) = U(x)"),
        ("3. 未見項目保守上界：", "U_unseen = Σ_{b: full} min_b（防範完全未進候選聯集之 Flow）"),
        ("4. 中點排序（點估計）：", "estimate(x) = L(x) + floor((U(x) − L(x)) / 2)，選出前 k 名集合 S"),
        ("5. 嚴格成員認證條件：", "min_{x ∈ S} L(x)  >  max( max_{y ∉ S} U(y),  U_unseen )"),
        ("6. 寬度與膨脹機制直覺：", "寬度 ∝ B·W/M = W/(M/B)；未追蹤區塊補上 min_b 亦可能膨脹短命熱門 Flow 中點。"),
    ], fill_color=SLATE_LIGHT, border_color=NAVY_MID, title_color=NAVY, accent_top=NAVY,
             title_size=14.8, body_size=12.1, space_after=7.0, line_spacing=1.22, v_align=MSO_ANCHOR.MIDDLE)

    def draw_interval(slide, x_start, y, length, color, label, font_sz=9.5):
        bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x_start), Inches(y), Inches(length), Inches(0.30))
        bar.adjustments[0] = 0.35
        bar.fill.solid()
        bar.fill.fore_color.rgb = color
        bar.line.fill.background()
        disable_shadow(bar)
        tf = bar.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.04)
        p = tf.paragraphs[0]
        p.text = label
        p.alignment = PP_ALIGN.CENTER
        p.font.name = FONT_MAIN
        p.font.size = Pt(font_sz)
        p.font.bold = True
        p.font.color.rgb = WHITE

    def draw_freq_axis(slide, x0, y_axis, length, color=SLATE_MID):
        shaft = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x0), Inches(y_axis + 0.055), Inches(length - 0.16), Inches(0.045))
        shaft.fill.solid()
        shaft.fill.fore_color.rgb = color
        shaft.line.fill.background()
        disable_shadow(shaft)
        head = slide.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(x0 + length - 0.18), Inches(y_axis), Inches(0.18), Inches(0.155))
        head.rotation = 90
        head.fill.solid()
        head.fill.fore_color.rgb = color
        head.line.fill.background()
        disable_shadow(head)
        add_label(slide, x0, y_axis + 0.15, 0.5, 0.22, "0", size=9.0, bold=True, color=SLATE_MID)
        add_label(slide, x0 + length - 1.65, y_axis + 0.15, 1.65, 0.22, "估計頻率區間（次數 f）", size=8.8, bold=True, color=SLATE_MID, align=PP_ALIGN.RIGHT)

    add_card(s6, 6.96, 1.36, 5.82, 2.68,
             title="情況 A：頻率區間嚴格分離 → 通過 Top-k 成員認證",
             bullets=["水平位置代表頻率大小：所選 Top-k 下界完全落在分隔線右側，無任何重疊。"],
             fill_color=GREEN_LIGHT, border_color=GREEN, title_color=GREEN, accent_top=GREEN,
             title_size=13.5, body_size=10.5, space_after=3.0)
    sep_a = s6.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(9.72), Inches(2.22), Inches(0.04), Inches(1.40))
    sep_a.fill.solid()
    sep_a.fill.fore_color.rgb = GREEN
    sep_a.line.fill.background()
    disable_shadow(sep_a)
    draw_interval(s6, 9.96, 2.34, 2.52, GREEN, "Top-k 候選區間 [min L(S), U]")
    draw_interval(s6, 7.22, 2.74, 2.28, SLATE_MID, "非 Top-k 上界 [L, max U(非S)]")
    draw_interval(s6, 7.22, 3.14, 1.75, BLUE, "未見項目 [0, U_unseen]")
    draw_freq_axis(s6, 7.22, 3.55, 5.30)
    add_label(s6, 8.20, 3.69, 3.20, 0.24, "max U  <  min L(S)（嚴格分離 ✅）", size=9.5, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

    add_card(s6, 6.96, 4.24, 5.82, 2.68,
             title="情況 B：頻率區間重疊 → 未認證（但不代表答案錯誤）",
             bullets=["中點排序仍可能猜對 Top-k，但區間交錯（或邊界平手）無法形式證明唯一性。"],
             fill_color=AMBER_BG, border_color=AMBER, title_color=AMBER, accent_top=AMBER,
             title_size=13.5, body_size=10.5, space_after=3.0)
    ov = s6.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(9.10), Inches(5.12), Inches(0.95), Inches(1.36))
    ov.fill.solid()
    ov.fill.fore_color.rgb = RED_LIGHT
    ov.line.color.rgb = RED_SOFT
    ov.line.width = Pt(1.0)
    set_dash(ov, "dash")
    disable_shadow(ov)
    draw_interval(s6, 9.10, 5.28, 2.85, TEAL, "Top-k 候選區間 [min L(S), U]")
    draw_interval(s6, 7.22, 5.76, 2.83, AMBER, "非 Top-k / 未見上界 [0, max U]")
    draw_freq_axis(s6, 7.22, 6.42, 5.30)
    add_label(s6, 8.25, 6.56, 3.00, 0.24, "重疊區：min L(S) ≤ max U（未認證 ⚠）", size=9.5, bold=True, color=RED_SOFT, align=PP_ALIGN.CENTER)
    set_notes(s6, "Bound-Aware 的核心價值在於把每個區塊的 Space-Saving 上下界加總起來。但需注意第 6 點機制直覺：對已滿且未追蹤某 Flow 的區塊，保守上界必須補上該區塊的 min_b，這雖保證真實頻率絕不越界，卻也會使短命熱門 Flow 的區間中點上膨，埋下後面 RQ3 在動態與真實流量中反輸 Naive 的伏筆。")

    # =========================================================================
    # P7: Hand-Checkable Walkthrough & 16-item Correctness Audit
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7, WHITE)
    add_header(s7, "視窗輪替手算案例與 16 項正確性稽核", "W=8、B=2、M=4 手算案例直接驗證核心程式，並於正式版完成 16 項 Correctness Audit（零違規）", 7)
    headers7 = ["案例", "查詢點", "視窗範圍", "視窗內 8 筆封包", "精確 Top-1", "回傳 Top-1", "區間 [L, U]", "U_unseen", "集合認證"]
    rows7 = [
        ["shift", "8", "1–8", "1 1 1 1 2 2 2 3", "1（4）", "1", "[4, 5]", "1", "是 ✅"],
        ["shift", "12", "5–12", "2 2 2 3 4 4 4 4", "4（4）", "4", "[4, 5]", "1", "是 ✅"],
        ["shift", "16", "9–16", "4 4 4 4 4 4 4 4", "4（8）", "4", "[8, 8]", "0", "是 ✅"],
        ["replacement", "8", "1–8", "1 2 3 4 5 6 7 8", "1（1）※", "3", "[1, 4]", "4", "否 ⚠"],
        ["replacement", "12", "5–12", "5 6 7 8 9 9 9 9", "9（4）", "9", "[4, 6]", "2", "是 ✅"],
        ["replacement", "16", "9–16", "9 9 9 9 9 9 9 9", "9（8）", "9", "[8, 8]", "0", "是 ✅"],
    ]
    add_table(s7, 0.55, 1.32, 12.23, 2.95, headers7, rows7,
              col_widths=[1.30, 0.85, 1.00, 2.45, 1.25, 1.15, 1.35, 1.25, 1.63],
              font_size=10.5, header_h=0.42, highlight_rows={3: AMBER_LIGHT},
              col_aligns=[PP_ALIGN.CENTER] * 9)
    add_card(s7, 0.55, 4.44, 5.96, 2.48, title="手算案例機制驗證（54 筆檢查零違規）", bullets=[
        ("邊界保護與淘汰（shift）：", "第 1–7 與 9–11 筆 ready() 皆回傳 false；第 9 筆一到整塊覆寫區塊 0，第 12 筆 ID 1 淘汰、ID 4 立即以 [4, 5] 取得認證。"),
        ("保守拒絕（replacement）：", "※ 第 8 筆 ID 1–8 全平手（次數 1），回傳 ID 3 屬有效答案，但 U_unseen = 4 使下界未嚴格分離，誠實回報「未認證」。"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL,
             title_size=13.6, body_size=11.4, space_after=7.0, line_spacing=1.22, v_align=MSO_ANCHOR.MIDDLE)
    add_card(s7, 6.82, 4.44, 5.96, 2.48, title="16 項 Correctness Audit（commit dbe7258）", bullets=[
        ("13 項單元與性質測試：", "含 637,971 項隨機差分與不變量檢查，於四個 stage 建置後皆全數通過。"),
        ("全程 --validate 與雙軌交叉驗證：", "含 F1 fresh ID 檢查補全、F6 episode 分類修正（Python vs. awk 最大差 0.00005 pp）；全部實驗 bound_violations = 0，44,078＋3,730 次認證查詢 100% 正確。"),
    ], fill_color=BLUE_LIGHT, border_color=BLUE, title_color=NAVY, accent_top=BLUE,
             title_size=13.6, body_size=11.4, space_after=7.0, line_spacing=1.22, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s7, "除了上方可逐筆手算的 shift 與 replacement 案例外，我們在正式執行前對 commit dbe7258 做了完整的 16 項 Correctness Audit：13 項測試涵蓋 637,971 項性質檢查全部通過；全部實驗皆開啟 --validate 檢查所有視窗內 ID 與真實次數為 0 的合併候選，達成零違規；並以獨立 awk 腳本交叉驗算 Episode 分類，確保分析數據完全可信。")

    # =========================================================================
    # P8: Experimental Setup & Bare-Metal Container Protocol
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8, WHITE)
    add_header(s8, "實驗設計與實體機受限 Container 協議", "於實體 Linux 主機 i7-12700KF 受限 Docker 內一次跑完全部 stage（run 20261207T151750Z-dbe7258）", 8)
    h8 = ["實驗範圍", "參數設定與規模"]
    r8 = [
        ["Part 1 / Part 2\n全資料流基準", "N = 10,000,000、A = 10,000、k = 100、Zipf α ∈ {0..3}\nPart 2：M ∈ {500..10K} vs. α-specific（147 筆，歷史常駐與 Recall 基準）"],
        ["Part 3 共同設定\n& 原四種情境", "N = 2M、A = 10K、W = 100K、k = 20、Q = 50K（39 查詢點：20 對齊 / 19 非對齊）\nα ∈ {1, 1.5, 2}×3 Seed、B ∈ {2, 4, 8}、6 預算 M ∈ {400..10000}（1,728 列，含 Periodic）"],
        ["5 種 Challenging\nWorkloads + Sweep", "switching（每 0.75W 換 20 ID）、burst（0.2W 突發）、repeated（1.3W 交替）\nneartie（40 近乎平手）、highcard（50% 單次雜訊 ID）→ 2,160 列＋因素 Sweep"],
        ["補充實驗 A3–A6\n& MAWI 真實 Trace", "A3 切換間隔（0.25W–2.0W）、A4 Burst 跨邊界、A6 8 相位（--blocks，Q=W/B）\nA5 MAWI samplepoint-F（5 段 × 2M IP 封包，約 18 s）：5-tuple 與來源位址（60 run）"],
    ]
    add_table(s8, 0.55, 1.34, 7.12, 5.56, h8, r8, col_widths=[1.72, 5.40],
              font_size=10.3, header_h=0.44, col_aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    add_card(s8, 7.88, 1.34, 4.90, 2.74, title="實體機受限 Container 與驗證", bullets=[
        ("硬體／OS：", "Intel i7-12700KF（31 GiB）、Ubuntu 24.04 HWE（Kernel 7.0），g++ 12.2.0 -O3 -std=c++17。"),
        ("容器隔離：", "--network none、非 root、--cap-drop ALL、唯讀 rootfs 與 git archive 快照；26 項檢查＋2 項超限實測 PASS。"),
        ("可追溯性：", "準確率用 cpuset 0–7；所有原始檔以 MANIFEST.sha256 與 raw.tar.gz 保存驗證。"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL,
             title_size=13.5, body_size=10.5, space_after=5.5, line_spacing=1.20, v_align=MSO_ANCHOR.MIDDLE)
    add_card(s8, 7.88, 4.24, 4.90, 2.66, title="Batch Benchmark 與計時規範", bullets=[
        ("單核獨立重播：", "cpuset 10,11 固定單一 P-core CPU 10；5 情境 × 3 α × 3 Seed × M∈{400, 1600, 6400} × 5 輪（輪替順序，CV 0.7%）。"),
        ("計時口徑禁止混用：", "準確率 CSV 的計時欄位屬併行逐筆計時，僅供欄位相容，效能一律以 batch_benchmark 為準。"),
        ("歷史參考：", "PR #7（Colima ARM64 VM）保留作為原始逐筆計時參考，不與實體機數值混比。"),
    ], fill_color=BLUE_LIGHT, border_color=BLUE, title_color=NAVY, accent_top=BLUE,
             title_size=13.5, body_size=10.5, space_after=5.5, line_spacing=1.20, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s8, "這頁總覽實體機受限 Container 的完整實驗協議。所有結果來自 commit dbe7258 上一次跑完的正式 run。除了補齊 Periodic-Reset 的原四情境 1,728 列外，新增五種預先登記的 Challenging Workloads（2,160 列）、因素 Sweep、A3/A4/A6 補充實驗、MAWI 真實 Trace（A5）以及在單一 P-core CPU 10 執行的 Batch Benchmark。")

    # =========================================================================
    # P9: Results I (Figure 6 & SS Budget Sensitivity)
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9, WHITE)
    add_header(s9, "驗證結果（一）：原論文 Figure 6 與 Space-Saving 預算敏感度", "整合既有已驗證之常駐空間與 Tie-aware Recall 數據（註：兩者執行時間尚未於實體機重跑）", 9)
    add_card(s9, 0.55, 1.34, 6.02, 4.24, title="Part 1｜Figure 6 部分重現（歷史基準，42 筆）",
             fill_color=WHITE, border_color=NAVY_MID, title_color=NAVY, accent_top=NAVY, title_size=13.5, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s9, INT_DIR / "results/comparison/figure6_comparison.png", 0.65, 1.80, 5.82, 3.68)

    add_card(s9, 6.76, 1.34, 6.02, 4.24, title="Part 2｜Space-Saving 預算敏感度（147 筆）",
             fill_color=WHITE, border_color=BLUE, title_color=BLUE, accent_top=BLUE, title_size=13.5, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s9, INT_DIR / "results/sensitivity/plots/ss_tie_recall.png", 6.86, 1.80, 5.82, 3.68)

    add_card(s9, 0.55, 5.72, 12.23, 1.22, title="Part 1 & Part 2 關鍵實證發現（確定性空間與準確度；十進位 KB）", bullets=[
        ("Part 1 空間交叉：", "α ≤ 1.0 退回全字母表（1,280.1 vs. CS 471.3 KB，非等記憶體）；α=1.5 需 764.2 KB（1.62×）；α ≥ 2.0 反超，α=3.0 僅 91.9 KB（省 5.13×）。"),
        ("Part 2 預算轉折：", "α=0 未滿全字母表僅 1.3%–3.7%；α=0.5 於 M=1K→2K 由 63.67% 驟升至 99.67%（M≥4K 達 100%）；α≥1.5 於 M=500（64.1 KB）即 100%。"),
    ], fill_color=SLATE_LIGHT, border_color=BORDER, title_color=NAVY,
             title_size=13.5, body_size=10.3, space_after=6.0, line_spacing=1.20, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s9, "這頁整理 Part 1 與 Part 2 的常駐空間與準確度結果。左側 Part 1 顯示 α≤1 因退回全字母表，Space-Saving 使用 1,280 KB 換得 100% Recall，要到 α≥2.0 才在空間上勝過 CountSketch。右側 Part 2 顯示 α=0.5 在 M=1000 到 2000 有明顯轉折，而 α≥1.5 在最小 M=500 就達 100% 抽樣 Recall。")

    # =========================================================================
    # P10: Results II (RQ1: Accuracy & Reset Boundary Mechanism)
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10, WHITE)
    add_header(s10, "驗證結果（二）：RQ1 準確度優勢來源與跨 Reset 邊界機制", "原四情境已飽和（+0.6–1.2 pp），真正優勢來自動態切換下的非對齊查詢；highcard 低 M 則反輸", 10)
    add_card(s10, 0.55, 1.32, 12.23, 2.52,
             title="Challenging Workloads（5 情境 × 6 預算）：Block − Periodic-Reset Tie-aware Recall 差異（pp）",
             fill_color=WHITE, border_color=TEAL, title_color=NAVY, accent_top=TEAL, title_size=12.8, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s10, NC_DIR / "accuracy/plots/challenging_diff_vs_periodic.png", 0.68, 1.72, 11.97, 2.04)

    h10 = ["情境（M=1,600）", "Cumulative", "Periodic\nAll / 對齊", "Naive B=2\nAll-query", "Naive B=8\nAll-query", "Naive B=2 − Periodic\n（9 配對差 / 勝敗）"]
    r10 = [
        ["static / shift", "98.95 / 68.45%", "99.22 / 100%", "100.00 / 100.00%", "99.86 / 99.97%", "+0.78 pp (9/0/0)"],
        ["switching", "49.72%", "90.91 / 99.67%", "100.00%", "100.00%", "+9.09 ±1.04 (9/0/0)"],
        ["burst", "61.25%", "89.96 / 100%", "99.93%", "99.93%", "+9.97 ±0.70 (9/0/0)"],
        ["repeated / neartie", "25.10 / 77.19%", "90.80 / 91.77%", "99.87 / 100.00%", "99.59 / 99.03%", "+9.07 / +8.23 (9/0/0)"],
        ["highcard (M=1600)", "97.99%", "98.92 / 100%", "99.69%", "90.27% (B=8輸)", "B=2 +0.77 / B=8 −8.65"],
        ["highcard (M=400)", "94.90%", "95.24 / 95.97%", "81.14%", "67.55%", "B=2 −14.10 / B=8 −27.69 (0/0/9)"],
    ]
    add_table(s10, 0.55, 3.96, 7.62, 2.94, h10, r10,
              col_widths=[1.52, 1.10, 1.15, 1.05, 1.10, 1.70], font_size=9.5, header_h=0.46,
              highlight_rows={4: AMBER_BG, 5: RED_LIGHT},
              col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])

    add_card(s10, 8.32, 3.96, 4.46, 2.94, title="為什麼贏？跨 Reset 邊界逐查詢分析", bullets=[
        ("對齊查詢（t = nW）：", "324 格中 291 格無任何配對是 Block 勝出（M≥1600 Periodic 已達 99.7–100%）。"),
        ("非對齊且熱門 Flow 在 Reset 前：", "Periodic 在 burst 掉到 78.46%、switching 掉到 80.35–81.70%（增 M 至 ≥6,400 仍卡 81.9%），Block (M/B≥200) 維持 98.7–100%。"),
        ("整體結論：", "動態情境整體勝 +6.8–10.0 pp（非對齊 +16–20 pp），highcard 低 M 則是明確弱點。"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL,
             title_size=13.0, body_size=10.3, space_after=5.5, line_spacing=1.18, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s10, "這頁回答 RQ1。上方橫幅圖清楚顯示在 burst、neartie、repeated、switching 四個動態情境，Block 領先 Periodic 約 7 到 10 個百分點（只看非對齊查詢更達 16 到 20 pp）；但在高基數 highcard 低記憶體時 Block 大幅輸給 Periodic 10 到 28 個百分點。右下方點出核心機制：只看對齊點 324 格有 291 格 Block 沒贏，Periodic 的損失幾乎全部發生在熱門 Flow 跨越上次 Reset 邊界的非對齊查詢（78–82%），增加 M 也無法補救。")

    # =========================================================================
    # P11: Results III (RQ2 & RQ3: B Selection, Certification & Bound-Aware Mechanism)
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11, WHITE)
    add_header(s11, "驗證結果（三）：RQ2 區塊粒度 B 與 RQ3 Bound-Aware 雙面效應", "Q=W/2 下 B=2 佔優（B=8 價值在細粒度查詢）；Bound-Aware 認證 100% 正確但動態/真實流較差", 11)
    add_card(s11, 0.55, 1.32, 12.23, 2.30,
             title="Bound-Aware − Naive（pp）：扣掉雜訊 error（有利）vs. 未追蹤 Block 保守上界膨脹（不利）",
             fill_color=WHITE, border_color=BLUE, title_color=BLUE, accent_top=BLUE, title_size=12.6, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s11, NC_DIR / "accuracy/plots/challenging_bound_minus_naive.png", 0.68, 1.70, 11.97, 1.84)

    add_card(s11, 0.55, 3.74, 12.23, 2.12,
             title="Bound-Aware 嚴格成員認證率（%）：M/B 比例主導認證門檻，44,078 次認證查詢 100% 正確",
             fill_color=WHITE, border_color=TEAL, title_color=TEAL, accent_top=TEAL, title_size=12.6, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s11, NC_DIR / "accuracy/plots/challenging_certification.png", 0.68, 4.12, 11.97, 1.66)

    add_card(s11, 0.55, 5.96, 3.92, 1.00, title="RQ2：Q=W/2 下 B=2 最佳", bullets=[
        "54 格中 B=2 在 51 格（Naive）/ 54 格（Bound）最佳；B=8 的價值在於支援每 W/8 查詢（見 A6）。",
    ], fill_color=SLATE_LIGHT, border_color=BORDER, title_color=NAVY, title_size=11.8, body_size=9.6, space_after=2.0, line_spacing=1.15, v_align=MSO_ANCHOR.MIDDLE)

    add_card(s11, 4.63, 5.96, 4.12, 1.00, title="RQ3 認證健全性（零違規）", bullets=[
        "44,078 次認證查詢集合 100% 正確（未認證僅 48–49%）；M/B ≥ 400 可穩定達 >96%（neartie 上限 80.1%）。",
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, title_size=11.8, body_size=9.6, space_after=2.0, line_spacing=1.15, v_align=MSO_ANCHOR.MIDDLE)

    add_card(s11, 8.91, 5.96, 3.87, 1.00, title="為何不建議預設使用 Bound-Aware？", bullets=[
        "switching 649/649 誤選皆為新注入 ID（膨脹達第 k 名 1.31×）；真實 MAWI M/B≤100 也全輸 Naive。",
    ], fill_color=AMBER_BG, border_color=AMBER, title_color=AMBER, title_size=11.8, body_size=9.6, space_after=2.0, line_spacing=1.15, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s11, "這頁呈現 RQ2 與 RQ3。上方圖顯示 Bound-Aware 並非總是贏過 Naive：在 highcard 低 M 時透過扣掉雜訊 error 贏 +4.1 到 +4.9 pp；但在 switching 與 burst 反而因未追蹤 Block 的保守上界膨脹短命熱門 Flow 的中點（M=400 B=8 達 -6.45 pp，649 個誤選全部是新注入 ID）。下方認證圖顯示認證率受 M/B 控制，且 44,078 次認證查詢全部 100% 正確。")

    # =========================================================================
    # P12: Results IV (A6 Query Phase, A3 Shift Interval & A5 MAWI Real Trace)
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12, WHITE)
    add_header(s12, "驗證結果（四）：查詢相位（A6）、切換間隔（A3）與 MAWI 真實 Trace（A5）", "證實主網格 φ=1/2 未高估優勢、B=8 支援每 W/8 細粒度查詢，並在真實網際網路流量復現非對齊優勢", 12)

    add_label(s12, 0.55, 1.24, 6.20, 0.28, "修訂 A6｜Periodic 隨相位 φ 單調上升 vs. Block 相位不變（M=1,600）", size=11.8, bold=True, color=NAVY)
    h12a = ["情境", "φ=0", "φ=1/8", "φ=4/8", "φ=7/8", "Naive B=8\n(8 相位)"]
    r12a = [
        ["switching", "99.7%", "63.4%", "81.7%", "98.2%", "99.9–100%"],
        ["burst", "100.0%", "65.8%", "79.4%", "94.5%", "99.9–100%"],
        ["repeated", "99.9%", "67.0%", "81.2%", "95.1%", "99.5–99.8%"],
        ["neartie", "100.0%", "74.6%", "83.1%", "92.7%", "98.9–99.4%"],
        ["static", "100.0%", "96.0%", "98.4%", "99.4%", "99.8–100%"],
        ["highcard", "100.0%", "94.6%", "97.8%", "99.2%", "90.0–90.5%"],
    ]
    add_table(s12, 0.55, 1.54, 6.20, 2.75, h12a, r12a,
              col_widths=[1.15, 0.85, 0.88, 0.88, 0.88, 1.56], font_size=9.5, header_h=0.44,
              highlight_rows={0: TEAL_LIGHT, 5: RED_LIGHT},
              col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])

    add_label(s12, 6.95, 1.24, 5.83, 0.28, "修訂 A5｜MAWI 真實 Trace（5 段 × 2M IP 封包，約 18 秒）", size=11.8, bold=True, color=NAVY)
    h12b = ["Flow Key / M", "Periodic\n對齊 / 非對齊", "Naive B=2\n非對齊", "Naive B=2 − Periodic\n（非對齊 5 段）"]
    r12b = [
        ["5-tuple / 400", "94.8 / 72.9%", "92.2%", "+19.3 pp (5/5 勝)"],
        ["5-tuple / 1600", "99.2 / 72.9%", "98.2%", "+25.3 pp (5/5 勝)"],
        ["5-tuple / 10000", "100.0 / 73.1%", "99.9%", "+26.9 pp (5/5 勝)"],
        ["來源位址 / 400", "99.8 / 89.1%", "99.2%", "+10.1 pp (5/5 勝)"],
        ["來源位址 / 1600", "100.0 / 89.2%", "99.9%", "+10.7 pp (5/5 勝)"],
    ]
    add_table(s12, 6.95, 1.54, 5.83, 2.75, h12b, r12b,
              col_widths=[1.45, 1.38, 1.00, 2.00], font_size=9.5, header_h=0.44,
              highlight_rows={1: TEAL_LIGHT, 2: TEAL_LIGHT},
              col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])

    add_card(s12, 0.55, 4.44, 6.20, 2.48, title="A6 相位與 A3 切換間隔關鍵發現", bullets=[
        ("未誇大主結果：", "switching 7 個非對齊相位平均差 +18.5 pp ≈ 主網格 φ=1/2 的 +18.3 pp；愈接近 Reset (φ=1/8) Periodic 落後愈慘（+33–37 pp）。"),
        ("細粒度查詢：", "M=1,600 時 Naive B=8 於多數情境全相位 ≥ 99.47%（僅 neartie 98.9%、highcard 90%），解鎖每 W/8 查詢。"),
        ("A3 非單調震盪：", "repeated 差距受切換點相對 Reset 相位支配：0.25/0.5/1.0W 約 +50 pp，0.75W +32.7 pp，1.3W +18.7 pp，2.0W +24.8 pp（E6 前半不成立）。"),
    ], fill_color=BLUE_LIGHT, border_color=BLUE, title_color=NAVY, accent_top=BLUE,
             title_size=13.0, body_size=10.2, space_after=5.0, line_spacing=1.18, v_align=MSO_ANCHOR.MIDDLE)

    add_card(s12, 6.95, 4.44, 5.83, 2.48, title="A5 真實 Trace 與未成立預期（誠實揭露）", bullets=[
        ("真實流量非對齊 60/60 格 5/5 勝：", "5-tuple Periodic 非對齊卡在 ~73%（增 M 至 10K 亦無效），Block 贏 +19–27 pp；3,730 次認證查詢全對、0 違規。"),
        ("推翻 Bound-Aware 低 M/B 優勢：", "MAWI M/B ≤ 100 全部 6 設定 Bound-Aware 均低於 Naive（5-tuple M=400 B=8 低 11.8 pp）。"),
        ("未成立之預先登記預期：", "E2 大部分、E5（W 越大越差／burst 越短越差）、E6（間隔越短差距越大）、E7（A4 跨 Block 較差）、E8 部分、E9(c) 皆如實報告不成立。"),
    ], fill_color=AMBER_BG, border_color=AMBER, title_color=AMBER, accent_top=AMBER,
             title_size=13.0, body_size=10.2, space_after=5.0, line_spacing=1.18, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s12, "這頁彙整三項重大補充驗證。左上 A6 顯示 Periodic 隨距上次 Reset 相位 φ 單調上升，Block 則幾乎不受相位影響（≤1.0 pp），而且 φ=1/2 幾乎等於非對齊平均，證實主網格沒有高估優勢。右上與右下 A5 MAWI 真實 Trace 證明非對齊優勢不是合成資料的假象：5-tuple 贏 +19 到 +27 pp，但同時也推翻了 Bound-Aware 在低 M/B 的優勢，全部 6 個低 M/B 設定都輸給 Naive。最後誠實列出 E2–E9 中未成立的預先登記預期。")

    # =========================================================================
    # P13: Results V (RQ4: Batch Benchmark & Timer Bias)
    # =========================================================================
    s13 = prs.slides.add_slide(blank)
    set_slide_bg(s13, WHITE)
    add_header(s13, "驗證結果（五）：RQ4 實體機 Batch Benchmark 與計時器偏差", "消除逐筆 Clock::now() 1.7–2.1× 膨脹與排序反轉；並量化高預算下查詢成本佔比", 13)
    add_card(s13, 0.55, 1.32, 4.65, 3.05,
             title="逐筆計時 vs. Batch 計時反轉方法排序（M=1,600）",
             fill_color=WHITE, border_color=RED_SOFT, title_color=RED_SOFT, accent_top=RED_SOFT, title_size=12.4, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s13, NC_DIR / "benchmark/plots/timing_method_comparison_M1600.png", 0.65, 1.72, 4.45, 2.55)

    add_card(s13, 5.36, 1.32, 7.42, 3.05,
             title="實體機 Query 延遲分布（µs，單核 P-core CPU 10 獨立重播）",
             fill_color=WHITE, border_color=NAVY_MID, title_color=NAVY, accent_top=NAVY, title_size=12.4, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s13, NC_DIR / "benchmark/plots/query_latency.png", 5.48, 1.78, 7.18, 2.45)

    h13 = ["M", "Update (batch, ns/pkt)\nCumul. / Periodic / Block", "Query 中位數 (µs)\nPeriodic / Naive B=8 / Bound B=8", "Bound / Naive\n查詢倍率", "B=8 單區間換算\nQuery / Update 佔比"]
    r13 = [
        ["400", "13.2 / 15.5 / 15.6–16.4", "14.5 / 24.3 / 49.3", "1.46×–2.10×", "Naive 3.0% / Bound 6.0%"],
        ["1600", "13.9 / 16.1 / 15.6–16.1", "63.2 / 100.8 / 203.8", "1.54×–2.09×", "Naive 12.6% / Bound 25.4%"],
        ["6400", "13.8 / 15.9 / 15.9–16.1", "99.6 / 357.5 / 679.9 (P99 1.12ms)", "1.51×–1.91×", "Naive 44.5% / Bound 84.7%"],
    ]
    add_table(s13, 0.55, 4.48, 7.42, 2.44, h13, r13,
              col_widths=[0.65, 1.85, 2.15, 1.12, 1.65], font_size=9.5, header_h=0.50,
              highlight_rows={2: AMBER_BG},
              col_aligns=[PP_ALIGN.CENTER] * 5)

    add_card(s13, 8.12, 4.48, 4.66, 2.44, title="RQ4 關鍵修正與記憶體結論", bullets=[
        ("Update 同級與反轉：", "Block 與 Periodic 同等級（配對差 −2.5% 到 +5.7%，不解讀幾 %），慢 Cumulative 13–26%；逐筆計時每筆多 11.8–14.1 ns 並使 Cumulative 誤排最後。"),
        ("Query 不可忽略：", "M=6400, B=8 時 Bound 查詢達單區間 Update 84.7%（推翻舊草稿「總在 10% 以下」說法）。"),
        ("Memory：", "常駐約 128 B/counter，同 M 差 <0.6%；Peak RSS 受 8 MB 串流主導無法分辨方法。"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL,
             title_size=12.6, body_size=9.9, space_after=4.5, line_spacing=1.16, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s13, "這頁呈現實體機 Batch Benchmark 的重要發現。左上圖直接證明了為什麼不能沿用舊的逐筆計時：在 3,375 次重播 checksum 完全相同下，逐筆讀取時鐘每封包多出 11.8 到 14.1 ns（膨脹 1.7 到 2.1 倍），而且在原交錯迴圈下讓其實最快的 Cumulative 看似最慢。扣除計時偏差後，Block 與 Periodic 更新成本同等級，比 Cumulative 慢 13–26%。但查詢成本隨 M 與 B 迅速膨脹，M=6400 B=8 時 Bound-Aware 查詢換算可達 update 成本的 84.7%。")

    # =========================================================================
    # P14: Final Conclusions, Practical Selection & Limitations
    # =========================================================================
    s14 = prs.slides.add_slide(blank)
    set_slide_bg(s14, WHITE)
    add_header(s14, "最終結論、實務選型建議與研究限制", "統整 RQ1–RQ5 實證取捨與應用選型準則，並完整保留實驗邊界與威脅聲明", 14)

    add_card(s14, 0.55, 1.32, 7.20, 2.66, title="核心結論（RQ1–RQ4）", bullets=[
        ("RQ1 優勢來源：", "價值不在整體 Recall 較高，而在任意 Block 邊界都能覆蓋完整最近 W 筆。動態切換非對齊勝 Periodic +16–20 pp，MAWI 5-tuple 勝 +19–27 pp（60/60 格 5/5 勝）；highcard 低 M 反輸 −10–28 pp。"),
        ("RQ2 粒度選擇：", "Q=W/2 時 B=2 最佳（51/54 與 54/54 格）；M/B 不足是主要失效因。B=8 價值在每 W/8 細粒度查詢。"),
        ("RQ3 & RQ4 認證與成本：", "44,078＋3,730 次認證 100% 正確，但動態與真實流量不建議預設用 Bound-Aware（膨脹短命 Flow 且查詢慢 1.5–2.1×、高 M 達 update 85%）；Update 成本 Block 與 Periodic 同級。"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL,
             title_size=13.2, body_size=10.0, space_after=4.5, line_spacing=1.16, v_align=MSO_ANCHOR.MIDDLE)

    h14 = ["使用條件（RQ5 實務選型）", "推薦方法", "關鍵依據與參數建議"]
    r14 = [
        ["只在 W 倍數（Reset 邊界）回報", "Periodic-Reset", "對齊 291/324 格不輸 Block、查詢最快、無合併暫存"],
        ["任意 Block 邊界查詢＋熱門 Flow 常更替（僅要排名）", "Naive Block Merge", "非對齊勝 +16–27 pp、避開膨脹損失、查詢較快；M/B≥200（查 W/8 選 B=8）"],
        ["需要「結果是否保證正確」之形式認證", "Bound-Aware", "認證查詢 100% 正確；建議 M/B ≥ 400（留意高 M 查詢成本）"],
        ["高基數海量單次 Flow＋低記憶體", "Periodic（避開大 B）", "highcard M=400 時 Block 輸 Periodic −10 到 −28 pp"],
        ["任何分布變動環境", "勿用 Cumulative", "shift 68%、switching 50%、repeated 25%，增 M 無效"],
    ]
    add_table(s14, 0.55, 4.10, 7.20, 2.82, h14, r14,
              col_widths=[2.25, 1.55, 3.40], font_size=9.2, header_h=0.40,
              highlight_rows={1: BLUE_LIGHT, 2: TEAL_LIGHT},
              col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT])

    add_card(s14, 7.94, 1.32, 4.84, 5.60, title="研究限制與邊界聲明（六項核心邊界）", bullets=[
        ("1. 流量與真實 Trace 範圍：", "主網格與 Sweep 為合成流量；MAWI 僅一條鏈路開頭約 18 秒 5 個連續片段（非獨立樣本），不得過度外推。"),
        ("2. 封包數視窗與邊界查詢：", "W 以封包數計（MAWI 約 0.2 秒），不等於時間視窗；僅支援 Block-aligned 查詢，延遲以 Q=50K 取樣。"),
        ("3. 統計與預先登記揭露：", "9 配對（3 α×3 Seed）非獨立故不做顯著性檢定；A4 5 查詢門檻於看過部分早期數字後訂定；A5 實作期曾看過 3 次小段／統計輸出；repeated 採固定相位。"),
        ("4. 單機效能與記憶體限制：", "單一 i7-12700KF（powersave＋turbo）量測；Peak RSS 無法區分方法、合併暫存空間未單獨量測。"),
        ("5. 計時欄位禁令：", "準確率 CSV 之時間欄位屬併行逐筆計時，僅供欄位相容，效能只看 batch_benchmark。"),
        ("6. 未實作競品與文獻範圍：", "FSW、Memento、Floating Top-k、Expiration Filter 僅作對照；Figure 6 缺 Probabilistic-InPlace；除 FSP/FSW 外文獻僅核對書目與摘要。"),
    ], fill_color=SLATE_LIGHT, border_color=NAVY, title_color=NAVY, accent_top=NAVY,
             title_size=13.4, body_size=9.8, space_after=5.5, line_spacing=1.18, v_align=MSO_ANCHOR.TOP)
    set_notes(s14, "最後一頁統整 RQ1–RQ5 結論、實務選型建議表與完整研究限制。一句話總結：Block-based Windowed Space-Saving 的核心價值在於任何區塊邊界都能看到完整的最近 W 筆封包；只需要排名時優先選 Naive（M/B≥200），需要結果可認證性時才選 Bound-Aware（M/B≥400），若僅需在視窗邊界回報或面對高基數低記憶體流量，Periodic-Reset 反而更精簡準確。謝謝大家！")

    prs.save(str(out_path))
    print(f"Saved presentation: {out_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "sdnfv_final_slides.pptx"
    build_presentation(out)
