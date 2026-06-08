import os
import csv
from datetime import datetime
import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from core.storage import storage

class Exporter:
    def __init__(self, output_dir="data/exports"):
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def _get_filename(self, prefix, ext):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.output_dir, f"{prefix}_{timestamp}.{ext}")

    def _format_time(self, ms):
        """Formats ms to MM:SS.ms"""
        if ms >= 999999999:
            return "DQ"
        total_seconds = ms / 1000.0
        mins = int(total_seconds // 60)
        secs = total_seconds % 60
        return f"{mins:02d}:{secs:06.3f}"

    def export_csv(self, data, prefix="ranking"):
        filepath = self._get_filename(prefix, "csv")
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Posicao", "Competidor", "Cavalo", "Categoria", "Tempo Bruto", "Penalidades", "Tempo Final"])
            for idx, row in enumerate(data, 1):
                writer.writerow([
                    idx,
                    row['competidor']['nome'],
                    row['competidor']['cavalo'],
                    row['competidor']['categoria'],
                    self._format_time(row['tempo_bruto_ms']),
                    f"+{row['penalidades_ms']/1000}s" if row['penalidades_ms'] > 0 else "-",
                    self._format_time(row['tempo_final_ms'])
                ])
        return filepath

    def export_excel(self, data, prefix="ranking"):
        filepath = self._get_filename(prefix, "xlsx")
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Ranking"
        
        headers = ["Posição", "Competidor", "Cavalo", "Categoria", "Tempo Bruto", "Penalidades", "Tempo Final"]
        ws.append(headers)
        
        for idx, row in enumerate(data, 1):
            ws.append([
                idx,
                row['competidor']['nome'],
                row['competidor']['cavalo'],
                row['competidor']['categoria'],
                self._format_time(row['tempo_bruto_ms']),
                f"+{row['penalidades_ms']/1000}s" if row['penalidades_ms'] > 0 else "-",
                self._format_time(row['tempo_final_ms'])
            ])
            
        wb.save(filepath)
        return filepath

    def export_pdf(self, data, prefix="ranking"):
        filepath = self._get_filename(prefix, "pdf")
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        elements = []
        styles = getSampleStyleSheet()
        
        elements.append(Paragraph("Ranking Oficial - Três Tambores", styles['Title']))
        elements.append(Spacer(1, 12))
        
        table_data = [["Pos", "Competidor", "Cavalo", "Categoria", "T. Final"]]
        for idx, row in enumerate(data, 1):
            table_data.append([
                str(idx),
                row['competidor']['nome'],
                row['competidor']['cavalo'],
                row['competidor']['categoria'],
                self._format_time(row['tempo_final_ms'])
            ])
            
        t = Table(table_data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(t)
        doc.build(elements)
        return filepath

exporter = Exporter()
