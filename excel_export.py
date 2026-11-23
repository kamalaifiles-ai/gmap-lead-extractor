import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import io

def generate_excel_file(leads):
    """
    Generates an Excel (.xlsx) workbook from a list of lead dictionaries.
    Returns bytes in a BytesIO buffer.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Google Maps Leads"
    
    headers = [
        "S.No.",
        "Company Name",
        "Category",
        "Phone / Mobile",
        "Email Address",
        "Website",
        "Address",
        "Rating",
        "Reviews",
        "Google Maps URL"
    ]
    
    ws.append(headers)
    
    # Header Styling
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center")
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    
    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
    
    # Rows
    for idx, lead in enumerate(leads, 1):
        row_data = [
            idx,
            lead.get('name', ''),
            lead.get('category', ''),
            lead.get('phone', ''),
            lead.get('email', ''),
            lead.get('website', ''),
            lead.get('address', ''),
            lead.get('rating', ''),
            lead.get('reviews', ''),
            lead.get('maps_link', '')
        ]
        ws.append(row_data)
        
        row_num = idx + 1
        for col_num in range(1, len(row_data) + 1):
            cell = ws.cell(row=row_num, column=col_num)
            cell.font = Font(name="Calibri", size=10)
            cell.border = thin_border
            if col_num in [1, 8, 9]:
                cell.alignment = center_align
            else:
                cell.alignment = left_align
                
    # Auto-fit column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or '')
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 45)
        
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output
