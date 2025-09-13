import re
import pandas as pd
from docx import Document

from mapper import ImprovedColumnMapper

def extract_from_docx(file_path):
    document = Document(file_path)
    table = document.tables[0]

    template_columns = [
        "№", "Наименование", "Характеристики", "Единица измерения",
        "Количество", "Место поставки", "Срок поставки", "Гарантия", "Код ОКПД-2"
    ]

    mapper = ImprovedColumnMapper(template_columns)
    table_columns = [re.sub(r"\s+", " ", cell.text).strip() for cell in table.rows[0].cells]
    fitting_columns = {mapper.map_column(name): name for name in table_columns}

    data = {col: [] for col in table_columns}

    for i, cell in enumerate(table.column_cells(0)):
        if not cell.text.strip():
            cell.text = str(i)

    for row in table.rows[1:]:
        for col_name, cell in zip(table_columns, row.cells):
            data[col_name].append(cell.text.strip())

    num_rows = len(next(iter(data.values()))) if data else 0
    
    result_data = {col: [] for col in template_columns}
    for tpl_col, src_col in fitting_columns.items():
        if src_col in data:
            result_data[tpl_col].extend(data[src_col])
    
    for col in template_columns:
        if len(result_data[col]) == 0:
            result_data[col] = [""] * num_rows
        elif len(result_data[col]) != num_rows:
            result_data[col].extend([""] * (num_rows - len(result_data[col])))
    
    return result_data