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


def add_header(slide, title, subtitle, page_num):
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
        sp.font.size = Pt(12.5)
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
    pgp.text = f"{page_num} / 12"
    pgp.alignment = PP_ALIGN.RIGHT
    pgp.font.name = FONT_MAIN
    pgp.font.size = Pt(9.5)
    pgp.font.bold = True
    pgp.font.color.rgb = NAVY


def add_card(slide, left, top, width, height, title=None, bullets=None, fill_color=SLATE_LIGHT,
             border_color=BORDER, title_color=NAVY, title_size=14.5, body_size=12.5,
             accent_top=None, space_after=5.0, line_spacing=1.20, v_align=MSO_ANCHOR.TOP,
             title_align=PP_ALIGN.LEFT):
    # Unified physical corner radius so accent cap, body, and border share exact curvature.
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
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.04)
        cell.margin_bottom = Inches(0.04)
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
            cell.margin_left = Inches(0.10)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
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
                p.line_spacing = 1.15
                if l_idx < len(lines) - 1:
                    p.space_after = Pt(2.5)
    return tbl_shape


def add_picture_fit(slide, img_path: Path, left, top, max_w, max_h):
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
        ("Akhilesh1004（學號待補）", "Part 1–3 核心演算法實作、四種流量情境、Periodic-Reset 與 Sensitivity 實驗框架"),
        ("何錦鵬（學號待補）", "Repo 建置、FSP/FSW 文獻對照、手算驗證、結果分析與 Linux VM 三輪序列重跑"),
        ("李曄（學號待補）", "整合書面報告與口頭簡報、跨實驗數據驗算解析與最終結論撰寫"),
    ]
    for idx, (name, role) in enumerate(members):
        x = 0.85 + idx * 3.96
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.60), Inches(3.71), Inches(1.75))
        card.adjustments[0] = 0.05
        card.fill.solid()
        card.fill.fore_color.rgb = NAVY_MID
        card.line.color.rgb = RGBColor(0x33, 0x4E, 0x68)
        card.line.width = Pt(1.2)
        disable_shadow(card)
        ctf = card.text_frame
        ctf.word_wrap = True
        ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
        ctf.margin_left = Inches(0.22)
        ctf.margin_right = Inches(0.22)
        ctf.margin_top = Inches(0.14)
        ctf.margin_bottom = Inches(0.14)
        p1 = ctf.paragraphs[0]
        p1.text = name
        p1.alignment = PP_ALIGN.LEFT
        p1.font.name = FONT_MAIN
        p1.font.size = Pt(15)
        p1.font.bold = True
        p1.font.color.rgb = RGBColor(0x5E, 0xEA, 0xD4)
        p1.space_after = Pt(8)
        p2 = ctf.add_paragraph()
        p2.text = role
        p2.alignment = PP_ALIGN.LEFT
        p2.font.name = FONT_MAIN
        p2.font.size = Pt(12)
        p2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
        p2.line_spacing = 1.32

    ft = s1.shapes.add_textbox(Inches(0.85), Inches(6.72), Inches(11.63), Inches(0.36))
    ftf = ft.text_frame
    ftf.margin_left = ftf.margin_top = 0
    fp = ftf.paragraphs[0]
    fp.text = "NYCU SDNFV Final Project  |  期末專題整合報告（含 2026-12-01 Linux VM M=1,600 三輪序列效能重跑與誤差棒）"
    fp.font.name = FONT_MAIN
    fp.font.size = Pt(11)
    fp.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
    set_notes(s1, "各位老師、助教大家好，我們這組的期末專題主題是 Block-based Windowed Space-Saving for Recent Top-k Flow Monitoring，探討有限計數器預算下，近期熱門 Flow 偵測在準確度、可認證性與資源成本之間的取捨。")

    # =========================================================================
    # P2: Motivation & Research Question
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2, WHITE)
    add_header(s2, "研究動機與核心問題", "聚焦於 Sliding Window 近期 Top-k 監控，解決累積型摘要的舊歷史汙染問題", 2)
    add_card(s2, 0.55, 1.36, 5.85, 5.54, title="為什麼需要 Sliding Window 近期 Top-k？", bullets=[
        ("即時監控痛點：", "SDN/NFV 流量工程、擁塞緩解與異常源頭偵測須掌握「最近一段時間」最熱門 Flow，而非開機至今的累積總量。"),
        ("原始 Space-Saving 的侷限：", "ICDT 2005 方法單調累加整段歷史、無法直接扣減過期封包；流量切換時舊熱門 Flow 長期佔據排名，導致嚴重延遲。"),
        ("精確滑動視窗成本過高：", "維護逐封包 FIFO 與完整雜湊表（Exact Sliding Window）需隨視窗 W 線性耗費記憶體，僅適合作為評估用 Oracle。"),
        ("本專題解法與比較：", "以「最近 W 筆封包」切分 B 區塊整塊淘汰，並系統比較 Periodic-Reset、Naive 與 Bound-Aware 的準確率、記憶體與效能優缺點。"),
    ], fill_color=SLATE_LIGHT, accent_top=NAVY, title_size=15.5, body_size=13.5, space_after=11.0, line_spacing=1.28, v_align=MSO_ANCHOR.TOP)

    add_card(s2, 6.68, 1.36, 6.10, 2.72, title="核心研究問題（Research Question）", bullets=[
        ("英文定義：", "Under a fixed counter budget, how do block granularity and summary aggregation strategies affect the accuracy, certifiability, detection delay, and processing overhead of recent Top-k flow monitoring?"),
        ("一句話白話：", "在固定 Counter 預算 M 下，區塊切分粒度（B）與摘要合併策略，如何影響近期 Top-k 偵測的準確率、可認證性、切換延遲與執行成本？"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL, title_size=15, body_size=12.8, space_after=9.0, line_spacing=1.26, v_align=MSO_ANCHOR.TOP)

    pillars = [
        ("1. 準確度與延遲", ["• Tie-aware Recall", "• All-query / Aligned", "• 切換覆蓋率與延遲"], BLUE, BLUE_LIGHT),
        ("2. 結果可認證性", ["• 保守上下界 [L, U]", "• 嚴格 Top-k 成員認證", "• 區間寬度與零違規"], TEAL, TEAL_LIGHT),
        ("3. 處理與空間成本", ["• Update / Query 時間", "• 同一 Linux 序列量測", "• 常駐結構 Bytes 開銷"], AMBER, AMBER_BG),
    ]
    for i, (ptitle, pbullets, pcol, pbg) in enumerate(pillars):
        add_card(s2, 6.68 + i * 2.08, 4.30, 1.94, 2.60, title=ptitle, bullets=pbullets,
                 fill_color=pbg, border_color=pcol, title_color=pcol, accent_top=pcol,
                 title_size=13.0, body_size=10.5, space_after=9.0, line_spacing=1.26, v_align=MSO_ANCHOR.TOP)
    set_notes(s2, "在 SDN/NFV 網路流量監控中，我們關心的是最近一段時間誰正在消耗頻寬，而不是開機至今的歷史累積排名。原始 Space-Saving 雖能壓縮記憶體，但計數單調累加、無法扣除過期封包，在流量切換時舊熱門 Flow 會汙染近期排名。若改用精確滑動視窗則記憶體會隨 W 線性膨脹。因此我們提出以最近 W 筆封包切分區塊的 Block-based Windowed Space-Saving，並在固定總預算 M 下系統性比較 Periodic-Reset、Naive 與 Bound-Aware 在準確率、可認證性、記憶體與效能上的設計優缺點。")

    # =========================================================================
    # P3: Three Parts Overview
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3, WHITE)
    add_header(s3, "專題三大組成與原論文重現界線", "由原論文重現出發，延伸至固定預算敏感度與區塊式滑動視窗核心研究", 3)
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
            ("目標：", "在固定總預算 M 下追蹤最近 W=100K 筆封包 Top-20。"),
            ("方法：", "比較 Cumulative、Periodic-Reset、Naive 與 Bound-Aware（B=2, 4, 8）。"),
            ("情境：", "Static / Abrupt Shift / Gradual / Overlap × 6 種預算 M。"),
        ]),
    ]
    for i, (title, role, col, bg, blts) in enumerate(parts):
        add_card(s3, 0.55 + i * 4.18, 1.38, 3.90, 3.30, title=f"{title}\n（{role}）", bullets=blts,
                 fill_color=bg, border_color=col, title_color=col, accent_top=col,
                 title_size=14.8, body_size=13.0, space_after=9.0, line_spacing=1.28, v_align=MSO_ANCHOR.MIDDLE)
    add_card(s3, 0.55, 4.92, 12.23, 1.98, title="Part 1 與原論文（ICDT 2005）之具體差異聲明", bullets=[
        ("部分重現：", "獨立以 C++17 實作 Space-Saving（LCU 雙向鏈結桶）與 CountSketch（7×8192 簽名雜湊＋median-of-three），未實作 Probabilistic-InPlace，非原作者原始碼。"),
        ("參數與退回政策：", "A=10,000、Vose Alias IID Zipf 與 CountSketch 維度皆為自選；Theorem 7 基於無雜訊 Zipf 模型，且 α < 1 退回全字母表、α = 1.0 截斷（α ≤ 1 非等記憶體比較）；至 α ≥ 2.0 空間方勝過 CountSketch。"),
    ], fill_color=AMBER_BG, border_color=AMBER, title_color=AMBER, accent_top=AMBER,
             title_size=14.5, body_size=12.4, space_after=8.0, line_spacing=1.28, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s3, "整個專題分為三個部分：Part 1 是原論文 Figure 6 的方法對齊部分重現，Part 2 補充 Space-Saving 在不同計數器預算下的敏感度，Part 3 是核心研究，探討 Block-based Windowed Space-Saving。我們也誠實註明未實作 Probabilistic-InPlace，且 α ≤ 1 採全字母表退回或截斷政策。")

    # =========================================================================
    # P4: Literature Comparison & NOT Full FSW
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4, WHITE)
    add_header(s4, "相關文獻比較與定位：本專案不是完整重現 FSW", "參考 Homem & Carvalho (2011) 與近期滑動視窗文獻，但嚴格區分架構與理論保證邊界", 4)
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
             title_size=14.0, body_size=11.4, space_after=6.5, line_spacing=1.22, v_align=MSO_ANCHOR.MIDDLE)
    add_card(s4, 8.28, 4.38, 4.50, 2.54, title="其他相關文獻任務區隔", bullets=[
        ("Floating Top-k (2019)：", "支援查詢時任意視窗長度；本專題僅支援固定 W 區塊對齊。"),
        ("Memento (2018)：", "門檻型 Heavy Hitter / HHH，非固定 k Top-k 排序認證。"),
        ("Expiration Filter (2025)：", "硬體交換器單筆自清理；本專題為 CPU 整塊淘汰原型。"),
        ("Mergeable Summaries (2013)：", "探討重壓縮可合併定理；本專題為查詢時保守區間加總。"),
    ], fill_color=SLATE_LIGHT, border_color=NAVY_MID, title_color=NAVY, accent_top=NAVY_MID,
             title_size=14.0, body_size=10.6, space_after=5.0, line_spacing=1.18, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s4, "我們特別精讀了 Homem & Carvalho 2011 年論文全文。FSW 建立在 Filtered Space-Saving 與時間直方圖之上，透過輪替直方圖桶逐批扣除過期資料；而我們保留原始 Space-Saving，將最近 W 筆封包切成 B 個區塊，以 Ring Buffer 整塊淘汰。因此我們明確聲明這不是 FSW 的完整重現，也不能直接搬用 FSW 定理，而是自行推導跨區塊保守上下界並以精確基準驗證。")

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
    for i, (st, sb, col) in enumerate(steps):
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
        p2.text = sb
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
            "• 認證：N/A（歷史範圍不符）",
        ]),
        ("Periodic-Reset\n(Tumbling Window)", AMBER, AMBER_BG, [
            "• 單一 M 計數器結構",
            "• t=nW 先查詢，第 nW+1 筆清空",
            "• 中間查詢點僅涵蓋部分視窗",
            "• 同步報告 All-query & Aligned",
        ]),
        ("Naive Block Merge\n(B = 2, 4, 8)", BLUE, BLUE_LIGHT, [
            "• M 平分給 B 份摘要（M/B）",
            "• 直接加總各區塊估計計數",
            "• 缺席區塊直接視作 0",
            "• 認證：N/A（無保守頻率界限）",
        ]),
        ("Bound-Aware Merge\n(本專題核心方法)", TEAL, TEAL_LIGHT, [
            "• M 平分給 B 份摘要（M/B）",
            "• 加總每區塊 [L_b, U_b] 與 U_unseen",
            "• 以區間中點排序 Top-k",
            "• 輸出嚴格成員與順序認證",
        ]),
    ]
    for i, (mt, mc, mbg, mblt) in enumerate(methods):
        add_card(s5, 0.55 + i * 3.11, 4.18, 2.90, 2.72, title=mt, bullets=mblt,
                 fill_color=mbg, border_color=mc, title_color=mc, accent_top=mc,
                 title_size=14.0, body_size=11.8, space_after=7.0, line_spacing=1.24, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s5, "這是我們的核心架構。上方展示 Ring Buffer 如何把最近 W 筆封包切成 B 個區塊，每收滿 W/B 筆就在下一筆覆寫最舊槽位，並只允許在區塊邊界查詢以確保涵蓋完整 W 筆。下方是相同預算 M 下的四種比較方法：Cumulative、補上的 Periodic-Reset、簡易加總 Naive，以及本專題的 Bound-Aware。")

    # =========================================================================
    # P6: Conservative Bound Merge & Certification (Redrawn with clear axis!)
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
        ("6. 寬度與參數直覺：", "最壞區間寬度 ∝ B·W/M = W/(M/B) → 固定 M 增 B 將拉寬區間、提高認證難度。"),
    ], fill_color=SLATE_LIGHT, border_color=NAVY_MID, title_color=NAVY, accent_top=NAVY,
             title_size=15.0, body_size=12.6, space_after=7.5, line_spacing=1.24, v_align=MSO_ANCHOR.MIDDLE)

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
        # Clean horizontal line + prominent right triangle arrowhead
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

    # Case A card: Strict separation on a frequency axis
    add_card(s6, 6.96, 1.36, 5.82, 2.68,
             title="情況 A：頻率區間嚴格分離 → 通過 Top-k 成員認證",
             bullets=["水平位置代表頻率大小：所選 Top-k 下界完全落在分隔線右側，無任何重疊。"],
             fill_color=GREEN_LIGHT, border_color=GREEN, title_color=GREEN, accent_top=GREEN,
             title_size=13.5, body_size=10.5, space_after=3.0)
    # Separator line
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

    # Case B card: Overlapping intervals on a frequency axis
    add_card(s6, 6.96, 4.24, 5.82, 2.68,
             title="情況 B：頻率區間重疊 → 未認證（但不代表答案錯誤）",
             bullets=["中點排序仍可能猜對 Top-k，但區間交錯（或邊界平手）無法形式證明唯一性。"],
             fill_color=AMBER_BG, border_color=AMBER, title_color=AMBER, accent_top=AMBER,
             title_size=13.5, body_size=10.5, space_after=3.0)
    # Highlight overlapping zone box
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

    set_notes(s6, "Bound-Aware 的核心價值在於把每個區塊的 Space-Saving 上下界加總起來。右側兩張示意圖以橫向數線表示頻率次數由左到右遞增：情況 A 中，所選 Top-k 的最小下界完全落在綠色分隔線右側，嚴格大於所有未選與未見上界，因此通過認證；情況 B 中，兩組區間在紅色虛線框處出現水平重疊，即使中點排序答對，系統也會誠實回報未認證，這並不代表答案錯誤。")

    # =========================================================================
    # P7: Hand-Checkable Window Rotation Walkthrough
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7, WHITE)
    add_header(s7, "視窗輪替與手算正確性驗證案例", "固定參數 W=8、B=2（每區塊 4 筆）、M=4（每區塊 2 計數器）、Top-1；直接驗證核心程式且零違規", 7)
    headers7 = ["案例", "查詢點", "視窗範圍", "視窗內 8 筆封包", "精確 Top-1", "回傳 Top-1", "區間 [L, U]", "U_unseen", "集合認證"]
    rows7 = [
        ["shift", "8", "1–8", "1 1 1 1 2 2 2 3", "1（4）", "1", "[4, 5]", "1", "是 ✅"],
        ["shift", "12", "5–12", "2 2 2 3 4 4 4 4", "4（4）", "4", "[4, 5]", "1", "是 ✅"],
        ["shift", "16", "9–16", "4 4 4 4 4 4 4 4", "4（8）", "4", "[8, 8]", "0", "是 ✅"],
        ["replacement", "8", "1–8", "1 2 3 4 5 6 7 8", "1（1）※", "3", "[1, 4]", "4", "否 ⚠"],
        ["replacement", "12", "5–12", "5 6 7 8 9 9 9 9", "9（4）", "9", "[4, 6]", "2", "是 ✅"],
        ["replacement", "16", "9–16", "9 9 9 9 9 9 9 9", "9（8）", "9", "[8, 8]", "0", "是 ✅"],
    ]
    add_table(s7, 0.55, 1.34, 12.23, 3.12, headers7, rows7,
              col_widths=[1.30, 0.85, 1.00, 2.45, 1.25, 1.15, 1.35, 1.25, 1.63],
              font_size=10.8, header_h=0.44, highlight_rows={3: AMBER_LIGHT},
              col_aligns=[PP_ALIGN.CENTER] * 9)
    add_card(s7, 0.55, 4.66, 5.96, 2.26, title="案例一 shift：區塊輪替、邊界拒絕與整塊淘汰", bullets=[
        ("邊界保護：", "第 1–7 筆（未滿視窗）與第 9–11 筆（覆寫最舊區塊後尚未填滿）呼叫 ready() 皆正確拒絕查詢。"),
        ("徹底淘汰：", "第 9 筆一到即整塊覆寫區塊 0；第 12 筆時舊熱門 ID 1 退出候選集合，新熱門 ID 4 以 [4, 5] 立即取得認證。"),
        ("區間收斂：", "第 16 筆兩區塊皆未滿且僅見 ID 4，U_unseen 歸零，界限精確收斂至 [8, 8]。"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL,
             title_size=14.0, body_size=11.6, space_after=6.0, line_spacing=1.22, v_align=MSO_ANCHOR.MIDDLE)
    add_card(s7, 6.82, 4.66, 5.96, 2.26, title="案例二 replacement：替換、平手與「未認證 ≠ 錯誤」", bullets=[
        ("強制替換：", "前兩區塊各有 4 種 ID 擠進 2 個計數器，兩區塊 min 皆為 2 → U_unseen = 2 + 2 = 4。"),
        ("保守拒絕：", "※ 第 8 筆 ID 1–8 全平手（次數皆 1），回傳 ID 3 屬有效答案，但下界 1 未大於 U_unseen=4，誠實回報「未認證」。"),
        ("零違規驗證：", "6 個查詢點 × ID 1–9（共 54 筆檢查）真實頻率全數落於 [L, U]，bound_violations = 0。"),
    ], fill_color=AMBER_BG, border_color=AMBER, title_color=AMBER, accent_top=AMBER,
             title_size=14.0, body_size=11.6, space_after=6.0, line_spacing=1.22, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s7, "在大規模實驗前，我們用 W=8、B=2、M=4 做了完全可手算的案例。shift 案例清楚展示第 9 筆整塊淘汰舊區塊、第 9 到 11 筆拒絕查詢，到第 12 筆舊來源 1 完全消失、新來源 4 立刻取得認證。replacement 第 8 筆所有來源真實次數都是 1，雖然回傳的 ID 3 其實是合法答案，但因為 U_unseen 是 4，系統誠實地回報未認證，直觀展現未認證不等於錯誤。")

    # =========================================================================
    # P8: Experimental Setup
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8, WHITE)
    add_header(s8, "實驗設計與公平評估協議", "統一參數與四種流量情境，並以雙口徑（All-query / Aligned-only）與 Linux VM 序列協議確保嚴謹性", 8)
    h8 = ["實驗項目", "核心參數設定"]
    r8 = [
        ["Part 1 / Part 2\n全資料流", "N = 10,000,000、A = 10,000、k = 100\nZipf α ∈ {0, 0.5, 1, 1.5, 2, 2.5, 3}\nPart 2：M ∈ {500, 1K, 2K, 4K, 8K, 10K} vs. α-specific（147 筆）"],
        ["Part 3\n滑動視窗", "N = 2,000,000、A = 10,000、W = 100,000、k = 20、查詢間隔 Q = 50,000\nα ∈ {1.0, 1.5, 2.0}、B ∈ {2, 4, 8}、M ∈ {400, 800, 1600, 3200, 6400, 10000}"],
        ["四種流量情境\n（Part 3）", "• static：全字母表 10,000 ID 單一 Zipf 分布\n• shift：第 1,050,000 筆後突變切換至互斥後半部 5,000 ID\n• gradual：切換後 1 個 W 內線性過渡\n• overlap：突變但保留原半部理論排名前 k/2 固定 ID"],
        ["查詢點配置", "每次 run 共 39 個查詢點（100K..2M 每隔 50K），其中 20 個位於完整 W 邊界"],
    ]
    add_table(s8, 0.55, 1.36, 6.72, 5.56, h8, r8, col_widths=[1.62, 5.10],
              font_size=11.0, header_h=0.46, col_aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT])
    add_card(s8, 7.50, 1.36, 5.28, 2.48, title="公平評估設計重點", bullets=[
        ("Tie-aware 準確率：", "允許第 k 名邊界同頻平手之有效替代，避免對平手情境誤懲罰。"),
        ("Periodic 雙口徑：", "同時呈現 All-query（39 點）與 Aligned（20 點）及 observed_window_fraction。"),
        ("巢狀變異原則：", "每種子先取 3 輪平均，再跨 3 種子算平均 ± 樣本 SD（非 9 獨立樣本），各 α 分開呈現。"),
    ], fill_color=BLUE_LIGHT, border_color=BLUE, title_color=NAVY, accent_top=BLUE,
             title_size=14.2, body_size=11.4, space_after=7.0, line_spacing=1.24, v_align=MSO_ANCHOR.MIDDLE)
    add_card(s8, 7.50, 4.04, 5.28, 2.88, title="Linux VM 序列重跑環境（2026-12-01）", bullets=[
        ("宿主與 VM：", "Apple M5 Pro（24 GiB, macOS 26.6.2）→ Colima VZ Linux ARM64（2 vCPU / 4 GiB, Kernel 7.0.0）。"),
        ("容器與編譯：", "Debian 12 容器（--cpuset-cpus=0, 2g, --network none）；GCC 12.2.0（-O3 -std=c++17）。"),
        ("序列執行範圍：", "M=1,600（8 方法）3 輪 × 288 筆 = 864 筆；先過 6 組測試、64 筆 --validate（0 違規）與暖機。"),
        ("未覆蓋邊界：", "非裸機 Linux；Figure 6、Part 2 與 6 預算 Periodic 掃描（1,728 筆）序列計時仍為待辦。"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL,
             title_size=14.2, body_size=10.9, space_after=6.0, line_spacing=1.22, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s8, "這頁說明實驗設計與序列重跑環境。Part 3 設計了四種情境並掃描 6 種預算 M 與 B=2, 4, 8。我們已於 Colima ARM64 Linux VM 的單 vCPU 離線 Debian 12 容器中完成預設 M=1,600 的三輪序列重跑，共 864 筆，並採巢狀統計：每種子先平均三輪再跨三種子算樣本 SD，不把 9 次量測當作 9 個獨立樣本。同時誠實揭露此為 Linux VM 環境，且 Figure 6 與 6 預算含 Periodic 的序列計時尚未重跑。")

    # =========================================================================
    # P9: Results I (Figure 6 & SS Budget Sensitivity)
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9, WHITE)
    add_header(s9, "驗證結果（一）：原論文 Figure 6 與 Space-Saving 預算敏感度", "整合既有已驗證之常駐空間與 Tie-aware Recall 數據（註：兩者執行時間尚未於 Linux VM 序列重跑）", 9)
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
    set_notes(s9, "這頁整理 Part 1 與 Part 2 目前已驗證的常駐空間與準確度結果。左側 Part 1 顯示 α≤1 因退回全字母表，Space-Saving 使用 1,280 KB 換得 100% Recall，到了 α=1.5 仍比 CountSketch 的 471 KB 大，要到 α≥2.0 才在空間上勝過 CountSketch，α=3.0 僅需 91.9 KB。右側 Part 2 顯示 α=0.5 在 M=1000 到 2000 有明顯轉折，而 α≥1.5 在最小 M=500 就達 100% 抽樣 Recall。須註明兩者執行時間屬歷史本地數據，尚未納入本次 Linux VM 序列重跑。")

    # =========================================================================
    # P10: Results II (M=1,600 4-Method Comparison)
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10, WHITE)
    add_header(s10, "驗證結果（二）：四方法家族與流量切換比較（M = 1,600）", "整合預設 M=1,600 非時間指標與 Linux ARM64 VM 三輪序列量測（864 筆零違規、非時間欄位 100% 一致）", 10)
    add_card(s10, 0.55, 1.34, 5.75, 4.24, title="Linux VM（α=1, M=1,600）四情境查詢總時間誤差棒",
             fill_color=WHITE, border_color=TEAL, title_color=NAVY, accent_top=TEAL, title_size=13.2, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s10, REPORT_DIR / "assets/linux_2026-12-01/query_ms_alpha1.png", 0.63, 1.78, 5.59, 3.72)

    h10 = ["方法（M=1600, Shift, α=1.0）", "All-query\nTie Recall", "Aligned\nTie Recall", "覆蓋率 /\n取樣延遲", "集合\n認證率", "Linux VM 查詢\n(ms ± 種子 SD)"]
    r10 = [
        ["Cumulative (B=0)", "66.32%", "66.75%", "45.5% / 390K", "N/A", "2.04 ± 0.03"],
        ["Periodic-Reset (B=0)", "99.10%", "100.00%", "98.6% / 3,102", "N/A", "2.05 ± 0.02"],
        ["Naive Merge (B=4)", "100.00%", "100.00%", "100% / 0", "N/A", "3.99 ± 0.09"],
        ["Bound-Aware (B=2)", "100.00%", "100.00%", "100% / 0", "97.44%", "5.78 ± 0.10"],
        ["Bound-Aware (B=4)", "100.00%", "100.00%", "100% / 0", "96.58%", "6.00 ± 0.06"],
        ["Bound-Aware (B=8)", "99.74%", "99.67%", "98.6% / 758", "67.52%", "6.62 ± 0.04"],
    ]
    add_table(s10, 6.45, 1.34, 6.33, 4.24, h10, r10,
              col_widths=[1.75, 0.85, 0.85, 1.05, 0.73, 1.10], font_size=9.8, header_h=0.64,
              highlight_rows={4: TEAL_LIGHT, 5: AMBER_LIGHT},
              col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER])

    add_card(s10, 0.55, 5.72, 12.23, 1.22, title="核心判讀（同口徑對齊：Shift、α=1.0；左圖繪製 α=1.0，α=1.5/2.0 趨勢一致且具表可查）", bullets=[
        ("準確度與記憶體：", "Periodic 邊界達 100%，但中間點僅覆蓋半窗（75.64%）；區塊法 B=2, 4 於所有合法查詢點均覆蓋完整 W（100% Recall）。三者常駐空間皆約 205 KB（差 <0.6%），但區塊法查詢須配置合併暫存雜湊表。"),
        ("認證價值與成本口徑：", "Bound-Aware B=4 查詢較 Naive 高約 1.51×（全體 CV 中位數 1.41%）、B=8 認證率降至 67.52%，證實「高準確不等於可認證」；計時受逐更新 overhead 與順序影響，視為相對趨勢不過度解讀。"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY,
             title_size=12.4, body_size=9.6, space_after=3.0, line_spacing=1.15, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s10, "這頁是預設 M=1,600 的核心定量對照，全部欄位嚴格對齊 Shift 情境、α=1.0 口徑。左側是在 Linux ARM64 VM 測得的 α=1.0 四情境查詢總時間誤差棒圖，其餘 α=1.5 與 2.0 完整統計亦記錄於 CSV 且排序趨勢一致。右側表格與下方摘要清楚呈現：Cumulative 因保留過期歷史 Recall 僅 66.32%；Periodic 在完整邊界達 100% 且查詢最省時 2.05 ms、不需額外合併暫存空間，但中間查詢點只覆蓋半個視窗；區塊法與 Periodic 常駐記憶體皆約 205 KB（差異不到 0.6%），B=2, 4 達成 100% Tie Recall 與超過 96.5% 認證率。我們也註明因沿用逐更新計時與固定順序，時間數字視為相對趨勢，不過度解讀微小差距。")

    # =========================================================================
    # P11: Results III (6-Budget Sensitivity)
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11, WHITE)
    add_header(s11, "驗證結果（三）：區塊數 B 與計數器預算 M 之三維度取捨", "既有 7 方法 × 6 預算（1,512 筆零違規）呈現 M/B 關鍵門檻；跨預算序列計時與 Periodic 補跑仍為待辦", 11)
    add_card(s11, 0.55, 1.34, 7.95, 2.72, title="維度一：準確度（α=1，6 預算 Tie-aware Recall｜歷史 7 方法）",
             fill_color=WHITE, border_color=BLUE, title_color=BLUE, accent_top=BLUE, title_size=13.2, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s11, INT_DIR / "results/sensitivity/plots/window_tie_recall_alpha1.png", 0.63, 1.78, 7.79, 2.20)

    add_card(s11, 0.55, 4.20, 7.95, 2.74, title="維度二：認證率（α=1，6 預算 Bound-Aware 集合認證率）",
             fill_color=WHITE, border_color=TEAL, title_color=TEAL, accent_top=TEAL, title_size=13.2, title_align=PP_ALIGN.CENTER)
    add_picture_fit(s11, INT_DIR / "results/sensitivity/plots/window_certification_rate_alpha1.png", 0.63, 4.64, 7.79, 2.22)

    add_card(s11, 8.70, 1.34, 4.08, 3.04, title="關鍵發現：M/B 比例主導認證門檻", bullets=[
        ("理論印證：", "區間寬度 ∝ B·W/M = W/(M/B)，由每區塊計數器 M/B 直接主導。"),
        ("M/B ≤ 100（Shift α=1）：", "(400, 4) 與 (800, 8) Recall 達 93.3%–95.9%，但認證率 0.00%（寬度 ~220）；中點排序勝 Naive +2.9 至 +3.3 個百分點。"),
        ("M/B = 400（Shift α=1）：", "(800, 2)、(1600, 4)、(3200, 8) 三組一致達 96.58% 認證率（寬度 1.8）。"),
        ("M ≥ 3,200：", "所有測試 B 值跨四情境皆穩定於 97.9%–98.8% 認證率（M=10K 為跨區塊總預算，非精確）。"),
    ], fill_color=TEAL_LIGHT, border_color=TEAL, title_color=NAVY, accent_top=TEAL,
             title_size=13.8, body_size=10.3, space_after=5.5, line_spacing=1.20, v_align=MSO_ANCHOR.MIDDLE)

    add_card(s11, 8.70, 4.52, 4.08, 2.42, title="維度三：空間與計時（含缺口聲明）", bullets=[
        ("常駐記憶體：", "隨總預算 M 線性成長（51 KB → 1.28 MB）；同 M 增 B 僅多 <0.6%（M=1,600 多 240–1,104 B）。"),
        ("Linux VM 查詢（M=1,600）：", "Bound-Aware 5.78–6.62 ms（Naive 1.42–1.75×）；更新路徑共享（56.5–60.9 ms）。"),
        ("待補邊界：", "此 6 預算 CSV 不含 Periodic-Reset，且跨 M 序列計時（1,728 筆）尚待於 Linux 主機補跑。"),
    ], fill_color=AMBER_BG, border_color=AMBER, title_color=AMBER, accent_top=AMBER,
             title_size=13.5, body_size=10.5, space_after=6.5, line_spacing=1.22, v_align=MSO_ANCHOR.MIDDLE)
    set_notes(s11, "這頁以 6 種預算 M=400 到 10,000 的既有 1,512 筆非時間數據，呈現準確度與認證率取捨。最關鍵的發現是每區塊預算 M/B 直接主導區間寬度與認證門檻：在 shift α=1 下，M/B≤100 時雖然 Recall 已達 93% 到 96%，但認證率為 0%，而且此時 Bound-Aware 中點排序反倒領先 Naive；當 M/B 達到 400，包含 (800,2)、(1600,4)、(3200,8) 三組配置一致達到 96.58% 認證率。右下方誠實註明：這批 6 預算資料尚未包含 Periodic-Reset，跨 M 序列計時仍待補跑。")

    # =========================================================================
    # P12: Final Conclusions & Limitations
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12, WHITE)
    add_header(s12, "最終結論與研究限制", "依實證數據回答區塊數 B 與計數器預算 M 對三大指標的影響，並誠實交代研究與量測邊界", 12)
    concs = [
        ("1. 對「準確度」的影響（B 與 M 的互動）", BLUE, BLUE_LIGHT, [
            "• M ≥ 1,600 時區塊法在四情境均達 99.8%–100% Tie Recall；極低預算（M=400, B=8）降至 91.8%–93.7%，且中點排序勝過 Naive（+1.1 至 +3.3 個百分點）。",
            "• Cumulative 動態情境落至 68.5%–79.6%（增 M 無效）；Periodic 完整邊界 100% 但中間點僅覆蓋半窗（75.64%）；區塊法於所有合法查詢點覆蓋完整 W。",
        ]),
        ("2. 對「認證率」的影響（M/B 決定認證門檻）", TEAL, TEAL_LIGHT, [
            "• 區間寬度隨 W/(M/B) 縮放，固定 M 增 B 將顯著降認證率（shift α=1, M=1,600：B=2/4/8 分別為 97.44% / 96.58% / 67.52%）。",
            "• M/B ≤ 100 出現「>93% Recall 但 0% 認證」；提升至 M/B ≥ 400 即穩定達 ≥96.58%，全部 Bound-Aware 記錄均達 bound_violations = 0。",
        ]),
        ("3. 對「記憶體與處理成本」的影響與實務選型建議", AMBER, AMBER_BG, [
            "• 記憶體（M=1,600）：三者常駐皆約 205 KB（差 <0.6%），遠優於隨 W 膨脹的精確視窗；主要差異在查詢階段區塊法須配置聯集暫存雜湊表。",
            "• 成本排序與選型：查詢成本 Periodic < Naive < Bound-Aware（佔總時間 ≤10%，視為相對趨勢）；要認證＋中途完整視窗 → Bound-Aware（M/B≥400），只求近似 → Naive，僅邊界回報 → Periodic。",
        ]),
    ]
    for i, (ct, cc, cbg, cblt) in enumerate(concs):
        add_card(s12, 0.55, 1.36 + i * 1.89, 7.15, 1.76, title=ct, bullets=cblt,
                 fill_color=cbg, border_color=cc, title_color=cc, accent_top=cc,
                 title_size=14.0, body_size=10.6, space_after=5.0, line_spacing=1.18, v_align=MSO_ANCHOR.MIDDLE)

    add_card(s12, 7.90, 1.36, 4.88, 5.54, title="研究限制與邊界聲明（六項核心邊界）", bullets=[
        ("1. 合成流量限制：", "皆為合成 Zipf 分布，尚未以真實網際網路 Trace 驗證；static 與動態情境活躍 ID 數不同。"),
        ("2. 區塊邊界查詢：", "僅支援滿 W 筆且位於 W/B 區塊邊界之查詢，非任意時刻滑動視窗。"),
        ("3. 取樣式延遲：", "偵測延遲為每 50K 查詢取樣，非逐封包告警，須搭配偵測覆蓋率判讀。"),
        ("4. 記憶體量測範圍：", "僅計常駐結構 bytes（非 Peak RSS），不含查詢暫存、配置器開銷與 Oracle；同 M 不等於同 bytes。"),
        ("5. 計時與 VM 邊界：", "單迴圈逐封包計時且 Naive/Bound 共享更新路徑；本次重跑於 Mac 上 ARM64 Linux VM（非裸機），僅涵蓋 M=1,600，Figure 6 與 6 預算含 Periodic（1,728 筆）序列計時仍待補跑。"),
        ("6. 非完整重現：", "Figure 6 省略 Probabilistic-InPlace（α≤1 全字母表）；Part 3 非 FSW，不搬用 FSW 定理；保留 THIRD_PARTY_NOTICES.md 授權聲明。"),
    ], fill_color=SLATE_LIGHT, border_color=NAVY, title_color=NAVY, accent_top=NAVY,
             title_size=14.2, body_size=10.9, space_after=7.5, line_spacing=1.22, v_align=MSO_ANCHOR.TOP)
    set_notes(s12, "最後一頁總結我們依實驗與敏感度數據得到的三大核心結論：準確度上，中高預算區塊法近乎滿分且於合法查詢點維持完整近期視窗；認證率上，由每區塊預算 M/B 決定門檻，M/B 達到 400 以上可穩定達 96.5% 以上認證率且全體零違規；記憶體與處理成本上，三種方法在相同總預算下常駐記憶體幾乎相同，差異主要在查詢時的合併暫存空間與查詢計算量，整體排序為 Periodic 小於 Naive 小於 Bound-Aware，但因沿用逐更新計時與固定順序，報告中僅視為相對趨勢、不過度解讀效能差異。右半部完整列出六項核心研究限制，確保嚴謹誠實的學術口徑。謝謝大家！")

    prs.save(str(out_path))
    print(f"Saved presentation: {out_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "sdnfv_final_slides.pptx"
    build_presentation(out)
