from PyPDF2 import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from io import BytesIO

# Ścieżki
input_path = r"C:\Users\Weronika\Desktop\Anna\IG\Human Skeleton.pdf"
output_path = r"C:\Users\Weronika\Desktop\Anna\IG\Human_Skeleton_KDP_8.5x11_bleed.pdf"

# Rozmiar docelowy (8.625 x 11.25 cala)
target_width = 8.625 * inch
target_height = 11.25 * inch

# Otwórz oryginalny PDF
reader = PdfReader(input_path)
writer = PdfWriter()

for page_num, page in enumerate(reader.pages, start=1):
    original_width = float(page.mediabox.width)
    original_height = float(page.mediabox.height)

    # Oblicz skalę proporcjonalną
    scale_x = target_width / original_width
    scale_y = target_height / original_height
    scale = min(scale_x, scale_y)

    new_width = original_width * scale
    new_height = original_height * scale

    x_offset = (target_width - new_width) / 2
    y_offset = (target_height - new_height) / 2

    # Utwórz pustą stronę docelową w ReportLab
    packet = BytesIO()
    c = canvas.Canvas(packet, pagesize=(target_width, target_height))
    c.scale(scale, scale)
    c.translate(x_offset / scale, y_offset / scale)
    c.save()

    packet.seek(0)
    temp_reader = PdfReader(packet)
    new_page = temp_reader.pages[0]

    # Nałóż oryginalną stronę na pustą
    new_page.merge_page(page)
    writer.add_page(new_page)

# Zapisz gotowy plik
with open(output_path, "wb") as f:
    writer.write(f)

print("✅ Zapisano poprawny plik:", output_path)
